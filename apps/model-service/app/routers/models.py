"""Model management endpoints."""

import logging
import time
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import verify_api_key
from app.core.config import settings
from app.core.redis import get_redis
from app.routers.predict import get_model_manager
from app.schemas.prediction import (
    ModelBackend,
    ModelListResponse,
    ModelRegisterRequest,
    ModelResponse,
    ModelStatus,
    ModelType,
)
from app.services.model_registry import ModelRegistry
from app.services.model_storage import ModelStorage

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_registry() -> ModelRegistry:
    """Get model registry instance."""
    redis = await get_redis()
    return ModelRegistry(redis)


@router.get("/", response_model=ModelListResponse)
async def list_models(
    backend: Optional[ModelBackend] = None,
    status: Optional[ModelStatus] = None,
    _: str = Depends(verify_api_key),
) -> ModelListResponse:
    """
    List all registered models.

    Supports filtering by backend and status.
    """
    registry = await get_registry()
    models = await registry.get_all()

    # Apply filters
    if backend:
        models = [m for m in models if m.backend == backend]
    if status:
        models = [m for m in models if m.status == status]

    # Convert to response format
    model_responses = [
        ModelResponse(
            id=m.id,
            name=m.name,
            backend=m.backend,
            model_type=m.model_type,
            status=m.status,
            supported_types=m.supported_types,
            description=m.description,
            version=m.version,
            tags=m.tags,
            created_at=m.created_at,
            updated_at=m.updated_at,
            error_message=m.error_message,
        )
        for m in models
    ]

    return ModelListResponse(
        models=model_responses,
        total=len(model_responses),
    )


@router.get("/{model_id}", response_model=ModelResponse)
async def get_model(
    model_id: str,
    _: str = Depends(verify_api_key),
) -> ModelResponse:
    """Get details of a specific model."""
    registry = await get_registry()
    model = await registry.get(model_id)

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model not found: {model_id}",
        )

    return ModelResponse(
        id=model.id,
        name=model.name,
        backend=model.backend,
        model_type=model.model_type,
        status=model.status,
        supported_types=model.supported_types,
        description=model.description,
        version=model.version,
        tags=model.tags,
        created_at=model.created_at,
        updated_at=model.updated_at,
        error_message=model.error_message,
    )


@router.post("/register", response_model=ModelResponse, status_code=status.HTTP_201_CREATED)
async def register_model(
    request: ModelRegisterRequest,
    _: str = Depends(verify_api_key),
) -> ModelResponse:
    """
    Register a new model.

    For LLM models, provide llm_provider and model_name in config.
    For ONNX/PyTorch models, provide file_path to model in MinIO.
    """
    registry = await get_registry()
    model_manager = get_model_manager()

    # Build config
    config = dict(request.config)

    # Handle LLM-specific configuration
    if request.backend == ModelBackend.LLM:
        if request.llm_provider:
            config["llm_provider"] = request.llm_provider
        if request.model_name:
            config["model_name"] = request.model_name

    # Register in Redis
    model = await registry.register(
        name=request.name,
        backend=request.backend,
        model_type=request.model_type,
        config=config,
        file_path=request.file_path,
        description=request.description,
        version=request.version,
        tags=request.tags,
        supported_types=request.supported_types,
    )

    # Load the model in the background
    try:
        await model_manager.load_model(
            model_id=model.id,
            backend=request.backend,
            config=config,
            file_path=request.file_path,
        )
        await registry.update_status(model.id, ModelStatus.READY)

    except Exception as e:
        logger.error(f"Failed to load model {model.id}: {e}")
        await registry.update_status(
            model.id,
            ModelStatus.ERROR,
            error_message=str(e),
        )

    # Get updated model
    model = await registry.get(model.id)

    return ModelResponse(
        id=model.id,
        name=model.name,
        backend=model.backend,
        model_type=model.model_type,
        status=model.status,
        supported_types=model.supported_types,
        description=model.description,
        version=model.version,
        tags=model.tags,
        created_at=model.created_at,
        updated_at=model.updated_at,
        error_message=model.error_message,
    )


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unregister_model(
    model_id: str,
    _: str = Depends(verify_api_key),
):
    """
    Unregister a model.

    This removes the model from the registry and unloads it from memory.
    The model file in MinIO is NOT deleted.
    """
    registry = await get_registry()
    model_manager = get_model_manager()

    # Check if model exists
    model = await registry.get(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model not found: {model_id}",
        )

    # Unload from memory
    try:
        await model_manager.unload_model(model_id)
    except Exception as e:
        logger.warning(f"Failed to unload model {model_id}: {e}")

    # Remove from registry
    await registry.delete(model_id)

    return None


@router.post("/{model_id}/reload", response_model=ModelResponse)
async def reload_model(
    model_id: str,
    _: str = Depends(verify_api_key),
) -> ModelResponse:
    """Reload a model (useful after updating model file)."""
    registry = await get_registry()
    model_manager = get_model_manager()

    model = await registry.get(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model not found: {model_id}",
        )

    # Update status to loading
    await registry.update_status(model_id, ModelStatus.LOADING)

    try:
        # Unload first
        await model_manager.unload_model(model_id)

        # Reload
        await model_manager.load_model(
            model_id=model_id,
            backend=model.backend,
            config=model.config,
            file_path=model.file_path,
        )

        await registry.update_status(model_id, ModelStatus.READY)

    except Exception as e:
        logger.error(f"Failed to reload model {model_id}: {e}")
        await registry.update_status(
            model_id,
            ModelStatus.ERROR,
            error_message=str(e),
        )

    # Get updated model
    model = await registry.get(model_id)

    return ModelResponse(
        id=model.id,
        name=model.name,
        backend=model.backend,
        model_type=model.model_type,
        status=model.status,
        supported_types=model.supported_types,
        description=model.description,
        version=model.version,
        tags=model.tags,
        created_at=model.created_at,
        updated_at=model.updated_at,
        error_message=model.error_message,
    )
