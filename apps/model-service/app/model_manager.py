"""Model manager for loading and managing inference backends."""

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from app.backends.base import BaseBackend
from app.backends.llm_adapter import LLMAdapter
from app.backends.onnx_backend import ONNXBackend
from app.backends.torch_backend import TorchBackend
from app.core.config import settings
from app.core.minio import get_minio_client
from app.core.redis import get_redis
from app.routers import metrics
from app.schemas.prediction import ModelBackend, ModelStatus
from app.services.model_registry import ModelRegistry
from app.services.model_storage import ModelStorage
from PIL import Image

logger = logging.getLogger(__name__)


class ModelManager:
    """
    Manages model loading, caching, and inference.

    Features:
    - Lazy loading of models
    - Model caching in memory
    - Automatic model unloading
    - Thread-safe access
    """

    def __init__(self):
        self._models: Dict[str, BaseBackend] = {}
        self._registry: Optional[ModelRegistry] = None
        self._storage: Optional[ModelStorage] = None
        self._lock = asyncio.Lock()

    async def initialize(self):
        """Initialize the model manager."""
        redis = await get_redis()
        self._registry = ModelRegistry(redis)

        minio_client = get_minio_client()
        self._storage = ModelStorage(minio_client)

        # Load all ready models from registry
        await self._load_registered_models()

        logger.info("Model manager initialized")

    async def shutdown(self):
        """Shutdown the model manager and unload all models."""
        for model_id in list(self._models.keys()):
            try:
                await self.unload_model(model_id)
            except Exception as e:
                logger.error(f"Failed to unload model {model_id}: {e}")

        self._models.clear()
        logger.info("Model manager shut down")

    async def _load_registered_models(self):
        """Load all models marked as ready in the registry."""
        if not self._registry:
            return

        models = await self._registry.get_all()
        for model in models:
            if model.status == ModelStatus.READY:
                try:
                    await self.load_model(
                        model_id=model.id,
                        backend=model.backend,
                        config=model.config,
                        file_path=model.file_path,
                    )
                except Exception as e:
                    logger.error(f"Failed to load registered model {model.id}: {e}")
                    await self._registry.update_status(
                        model.id,
                        ModelStatus.ERROR,
                        error_message=str(e),
                    )

    async def load_model(
        self,
        model_id: str,
        backend: ModelBackend,
        config: Dict[str, Any],
        file_path: Optional[str] = None,
    ) -> BaseBackend:
        """
        Load a model into memory.

        Args:
            model_id: Unique model identifier
            backend: Backend type (llm, onnx, pytorch)
            config: Backend-specific configuration
            file_path: Path to model file in MinIO (for onnx/pytorch)

        Returns:
            Loaded backend instance
        """
        async with self._lock:
            # Check if already loaded
            if model_id in self._models:
                return self._models[model_id]

            start_time = time.time()

            # Create backend instance
            if backend == ModelBackend.LLM:
                model = LLMAdapter(model_id, config)
            elif backend == ModelBackend.ONNX:
                model = ONNXBackend(model_id, config)
            elif backend == ModelBackend.PYTORCH:
                model = TorchBackend(model_id, config)
            else:
                raise ValueError(f"Unsupported backend: {backend}")

            # Get local path for model file
            local_path = None
            if file_path and backend != ModelBackend.LLM:
                # Download from MinIO to local cache
                local_path = await self._storage.download(file_path)

            # Load the model
            await model.load(local_path)

            # Store in memory
            self._models[model_id] = model

            # Update metrics
            load_time = time.time() - start_time
            metrics.record_model_load(backend.value, load_time)
            metrics.update_model_counts(
                loaded=len(self._models),
                total=await self._registry.count() if self._registry else 1,
            )

            logger.info(f"Loaded model {model_id} in {load_time:.2f}s")

            return model

    async def unload_model(self, model_id: str):
        """Unload a model from memory."""
        async with self._lock:
            if model_id not in self._models:
                return

            model = self._models.pop(model_id)
            await model.unload()

            metrics.update_model_counts(
                loaded=len(self._models),
                total=await self._registry.count() if self._registry else 0,
            )

            logger.info(f"Unloaded model {model_id}")

    async def has_model(self, model_id: str) -> bool:
        """Check if a model is available."""
        if model_id in self._models:
            return True

        if self._registry:
            return await self._registry.exists(model_id)

        return False

    async def get_model(self, model_id: str) -> Optional[BaseBackend]:
        """Get a loaded model, loading it if necessary."""
        # Check if already loaded
        if model_id in self._models:
            return self._models[model_id]

        # Try to load from registry
        if self._registry:
            metadata = await self._registry.get(model_id)
            if metadata:
                return await self.load_model(
                    model_id=model_id,
                    backend=metadata.backend,
                    config=metadata.config,
                    file_path=metadata.file_path,
                )

        return None

    async def predict(
        self, model_id: str, image: Image.Image, **kwargs
    ) -> Dict[str, Any]:
        """
        Run prediction on a single image.

        Args:
            model_id: Model ID to use
            image: PIL Image to process
            **kwargs: Additional prediction options

        Returns:
            Prediction result dictionary
        """
        start_time = time.time()

        # Get or load model
        model = await self.get_model(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        # Run prediction
        result = await model.predict(image, **kwargs)

        # Update last used timestamp
        if self._registry:
            await self._registry.update_last_used(model_id)

        # Record metrics
        duration = time.time() - start_time
        metrics.record_prediction(model_id, model.model_type, duration)

        return result

    async def predict_batch(
        self, model_id: str, images: List[Image.Image], **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Run batch prediction on multiple images.

        Args:
            model_id: Model ID to use
            images: List of PIL Images to process
            **kwargs: Additional prediction options

        Returns:
            List of prediction result dictionaries
        """
        start_time = time.time()

        # Get or load model
        model = await self.get_model(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        # Run batch prediction
        results = await model.predict_batch(images, **kwargs)

        # Update last used timestamp
        if self._registry:
            await self._registry.update_last_used(model_id)

        # Record metrics
        duration = time.time() - start_time
        metrics.record_prediction(model_id, model.model_type, duration)

        return results

    @property
    def loaded_models(self) -> List[str]:
        """Get list of loaded model IDs."""
        return list(self._models.keys())


# Global model manager instance
_model_manager: Optional[ModelManager] = None


def get_model_manager() -> ModelManager:
    """Get the global model manager instance."""
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager()
    return _model_manager
