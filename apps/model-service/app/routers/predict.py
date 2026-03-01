"""Prediction endpoints."""

import base64
import io
import logging
import time
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, status
from PIL import Image

from app.core.auth import verify_api_key
from app.schemas.prediction import (
    BatchPredictRequest,
    BatchPredictResponse,
    PredictRequest,
    PredictionResult,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Security: Maximum image size in bytes (100MB)
MAX_IMAGE_SIZE = 100 * 1024 * 1024

# Security: Maximum image dimension (width or height in pixels)
MAX_DIMENSION = 10000

# Global model manager (initialized in main.py)
_model_manager = None


def get_model_manager():
    """Get the global model manager instance."""
    global _model_manager
    if _model_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model manager not initialized",
        )
    return _model_manager


def set_model_manager(manager):
    """Set the global model manager instance."""
    global _model_manager
    _model_manager = manager


class ImageValidationError(ValueError):
    """Raised when image validation fails."""
    pass


def validate_image_size(image_bytes: bytes) -> None:
    """
    Validate the size of decoded image bytes.

    Args:
        image_bytes: Raw bytes of the image

    Raises:
        ImageValidationError: If the image exceeds MAX_IMAGE_SIZE
    """
    size = len(image_bytes)
    if size > MAX_IMAGE_SIZE:
        raise ImageValidationError(
            f"Image size ({size} bytes) exceeds maximum allowed "
            f"({MAX_IMAGE_SIZE} bytes)"
        )


def validate_image_dimensions(image: Image.Image) -> None:
    """
    Validate image dimensions.

    Args:
        image: PIL Image to validate

    Raises:
        ImageValidationError: If image dimensions exceed MAX_DIMENSION
    """
    width, height = image.size

    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ImageValidationError(
            f"Image dimensions ({width}x{height}) exceed maximum allowed "
            f"({MAX_DIMENSION}x{MAX_DIMENSION})"
        )

    if width <= 0 or height <= 0:
        raise ImageValidationError(
            f"Invalid image dimensions: {width}x{height}"
        )


def decode_image(image_data: str) -> Image.Image:
    """
    Decode base64 image data to PIL Image with security validation.

    Handles both:
    - Raw base64: "iVBORw0KGgo..."
    - Data URI: "data:image/png;base64,iVBORw0KGgo..."

    Security validations:
    - Maximum image size (100MB)
    - Maximum image dimensions (10000x10000)

    Args:
        image_data: Base64 encoded image string

    Returns:
        PIL Image object

    Raises:
        ImageValidationError: If validation fails
        ValueError: If decoding fails
    """
    # Handle data URI prefix
    if image_data.startswith("data:"):
        # Extract base64 part after comma
        image_data = image_data.split(",", 1)[1]

    try:
        # Decode base64
        image_bytes = base64.b64decode(image_data)

        # Security: Validate size before loading
        validate_image_size(image_bytes)

        # Load image
        image = Image.open(io.BytesIO(image_bytes))

        # Security: Validate dimensions
        validate_image_dimensions(image)

        # Ensure image is loaded (detects some corrupted images)
        image.load()

        return image

    except ImageValidationError:
        # Re-raise validation errors
        raise
    except base64.binascii.Error as e:
        raise ValueError(f"Invalid base64 encoding: {e}")
    except Image.UnidentifiedImageError as e:
        raise ValueError(f"Unsupported image format: {e}")
    except Image.DecompressionBombError as e:
        raise ImageValidationError(
            f"Image exceeds decompression bomb limit: {e}"
        )
    except Exception as e:
        raise ValueError(f"Failed to decode image: {e}")


@router.post("/predict", response_model=PredictionResult)
async def predict(
    request: PredictRequest,
    _: str = Depends(verify_api_key),
) -> PredictionResult:
    """
    Run inference on a single image.

    Args:
        request: Prediction request containing model_id and base64 image

    Returns:
        Prediction result with annotations
    """
    start_time = time.time()
    model_manager = get_model_manager()

    # Validate model exists
    if not await model_manager.has_model(request.model_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model not found: {request.model_id}",
        )

    # Decode and validate image
    try:
        image = decode_image(request.image)
    except ImageValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    # Run prediction
    try:
        result = await model_manager.predict(
            model_id=request.model_id,
            image=image,
            **request.options,
        )

        elapsed_ms = (time.time() - start_time) * 1000

        return PredictionResult(
            model_id=request.model_id,
            model_type=result.get("model_type", "unknown"),
            annotations=result.get("annotations", []),
            processing_time_ms=elapsed_ms,
            metadata=result.get("metadata"),
        )

    except Exception as e:
        logger.error(f"Prediction failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}",
        )


@router.post("/batch_predict", response_model=BatchPredictResponse)
async def batch_predict(
    request: BatchPredictRequest,
    _: str = Depends(verify_api_key),
) -> BatchPredictResponse:
    """
    Run inference on multiple images.

    Args:
        request: Batch prediction request with model_id and list of base64 images

    Returns:
        Batch prediction results
    """
    start_time = time.time()
    model_manager = get_model_manager()

    # Validate model exists
    if not await model_manager.has_model(request.model_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model not found: {request.model_id}",
        )

    # Decode and validate images
    images = []
    for i, image_data in enumerate(request.images):
        try:
            image = decode_image(image_data)
            images.append(image)
        except ImageValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Image {i}: {str(e)}",
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image {i}: {str(e)}",
            )

    # Run batch prediction
    try:
        results = await model_manager.predict_batch(
            model_id=request.model_id,
            images=images,
            **request.options,
        )

        elapsed_ms = (time.time() - start_time) * 1000

        # Build response
        prediction_results = []
        for i, result in enumerate(results):
            prediction_results.append(
                PredictionResult(
                    model_id=request.model_id,
                    model_type=result.get("model_type", "unknown"),
                    annotations=result.get("annotations", []),
                    processing_time_ms=elapsed_ms / len(request.images),
                    metadata=result.get("metadata"),
                )
            )

        return BatchPredictResponse(
            model_id=request.model_id,
            results=prediction_results,
            total_processing_time_ms=elapsed_ms,
        )

    except Exception as e:
        logger.error(f"Batch prediction failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch prediction failed: {str(e)}",
        )
