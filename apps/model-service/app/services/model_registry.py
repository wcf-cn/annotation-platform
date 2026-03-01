"""Model registry using Redis."""

import json
import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis.asyncio as redis

from app.core.config import settings
from app.schemas.prediction import (
    ModelBackend,
    ModelMetadata,
    ModelStatus,
    ModelType,
)

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Redis-based model registry.

    Stores model metadata in Redis Hash structures for:
    - Fast lookups
    - Distributed access
    - Automatic expiration handling
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.key_prefix = settings.MODEL_KEY_PREFIX
        self.list_key = settings.MODEL_LIST_KEY

    def _model_key(self, model_id: str) -> str:
        """Get Redis key for a model."""
        return f"{self.key_prefix}{model_id}"

    async def register(
        self,
        name: str,
        backend: ModelBackend,
        model_type: ModelType,
        config: Dict[str, Any],
        file_path: Optional[str] = None,
        description: Optional[str] = None,
        version: Optional[str] = None,
        tags: Optional[List[str]] = None,
        supported_types: Optional[List[str]] = None,
    ) -> ModelMetadata:
        """
        Register a new model.

        Args:
            name: Model name
            backend: Model backend (llm, onnx, pytorch)
            model_type: Model type (object_detection, classification, etc.)
            config: Backend-specific configuration
            file_path: Path to model file in MinIO
            description: Model description
            version: Model version
            tags: List of tags
            supported_types: List of supported annotation types

        Returns:
            ModelMetadata for the registered model
        """
        model_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()

        metadata = ModelMetadata(
            id=model_id,
            name=name,
            backend=backend,
            model_type=model_type,
            status=ModelStatus.LOADING,
            file_path=file_path,
            config=config,
            description=description,
            version=version,
            tags=tags or [],
            supported_types=supported_types or [],
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now),
        )

        # Store in Redis
        key = self._model_key(model_id)
        data = metadata.model_dump(mode="json")

        # Convert datetime to ISO string for Redis
        data["created_at"] = now
        data["updated_at"] = now

        await self.redis.hset(key, mapping={k: json.dumps(v) if isinstance(v, (dict, list)) else str(v) for k, v in data.items()})

        # Add to model list
        await self.redis.sadd(self.list_key, model_id)

        logger.info(f"Registered model: {name} (id={model_id}, backend={backend})")

        return metadata

    async def get(self, model_id: str) -> Optional[ModelMetadata]:
        """Get model metadata by ID."""
        key = self._model_key(model_id)
        data = await self.redis.hgetall(key)

        if not data:
            return None

        # Convert Redis hash to ModelMetadata
        metadata = self._parse_redis_data(data)
        return metadata

    async def get_all(self) -> List[ModelMetadata]:
        """Get all registered models."""
        model_ids = await self.redis.smembers(self.list_key)
        models = []

        for model_id in model_ids:
            metadata = await self.get(model_id)
            if metadata:
                models.append(metadata)

        return models

    async def update_status(
        self, model_id: str, status: ModelStatus, error_message: Optional[str] = None
    ) -> bool:
        """Update model status."""
        key = self._model_key(model_id)

        if not await self.redis.exists(key):
            return False

        updates = {
            "status": status.value,
            "updated_at": datetime.utcnow().isoformat(),
        }

        if error_message:
            updates["error_message"] = error_message

        if status == ModelStatus.READY:
            updates["load_time_ms"] = time.time() * 1000

        await self.redis.hset(key, mapping={k: v for k, v in updates.items()})

        logger.info(f"Updated model {model_id} status to {status}")

        return True

    async def update_last_used(self, model_id: str) -> bool:
        """Update last used timestamp for a model."""
        key = self._model_key(model_id)

        if not await self.redis.exists(key):
            return False

        await self.redis.hset(
            key,
            mapping={"last_used": datetime.utcnow().isoformat()},
        )

        return True

    async def delete(self, model_id: str) -> bool:
        """Unregister a model."""
        key = self._model_key(model_id)

        if not await self.redis.exists(key):
            return False

        # Remove from model list
        await self.redis.srem(self.list_key, model_id)

        # Delete model data
        await self.redis.delete(key)

        logger.info(f"Deleted model: {model_id}")

        return True

    async def exists(self, model_id: str) -> bool:
        """Check if a model exists."""
        key = self._model_key(model_id)
        return await self.redis.exists(key) > 0

    async def count(self) -> int:
        """Get count of registered models."""
        return await self.redis.scard(self.list_key)

    async def count_by_status(self, status: ModelStatus) -> int:
        """Get count of models with specific status."""
        models = await self.get_all()
        return sum(1 for m in models if m.status == status)

    def _parse_redis_data(self, data: Dict[str, str]) -> ModelMetadata:
        """Parse Redis hash data into ModelMetadata."""
        # Parse JSON fields
        config = json.loads(data.get("config", "{}"))
        supported_types = json.loads(data.get("supported_types", "[]"))
        tags = json.loads(data.get("tags", "[]"))

        # Parse datetime fields
        created_at = data.get("created_at")
        updated_at = data.get("updated_at")
        last_used = data.get("last_used")

        return ModelMetadata(
            id=data.get("id", ""),
            name=data.get("name", ""),
            backend=ModelBackend(data.get("backend", "onnx")),
            model_type=ModelType(data.get("model_type", "object_detection")),
            status=ModelStatus(data.get("status", "loading")),
            file_path=data.get("file_path") or None,
            file_size=int(data.get("file_size", 0)) if data.get("file_size") else None,
            config=config,
            description=data.get("description") or None,
            version=data.get("version") or None,
            tags=tags,
            supported_types=supported_types,
            created_at=datetime.fromisoformat(created_at) if created_at else datetime.utcnow(),
            updated_at=datetime.fromisoformat(updated_at) if updated_at else datetime.utcnow(),
            last_used=datetime.fromisoformat(last_used) if last_used else None,
            load_time_ms=float(data.get("load_time_ms", 0)) if data.get("load_time_ms") else None,
            error_message=data.get("error_message") or None,
        )
