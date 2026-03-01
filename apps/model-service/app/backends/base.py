"""Abstract base class for inference backends."""

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from PIL import Image

logger = logging.getLogger(__name__)


class BaseBackend(ABC):
    """
    Abstract base class for model inference backends.

    All inference backends (ONNX, PyTorch, LLM) must inherit from this class
    and implement the required methods.
    """

    def __init__(self, model_id: str, config: Dict[str, Any]):
        """
        Initialize the backend.

        Args:
            model_id: Unique identifier for the model
            config: Backend-specific configuration
        """
        self.model_id = model_id
        self.config = config
        self._is_loaded = False
        self.logger = logging.getLogger(f"{self.__class__.__name__}:{model_id}")

    @abstractmethod
    async def load(self, model_path: Optional[str] = None) -> None:
        """
        Load the model into memory.

        Args:
            model_path: Path to the model file (local or remote)
        """
        pass

    @abstractmethod
    async def unload(self) -> None:
        """Unload the model from memory."""
        pass

    @abstractmethod
    async def predict(self, image: Image.Image, **kwargs) -> Dict[str, Any]:
        """
        Run inference on a single image.

        Args:
            image: PIL Image object
            **kwargs: Additional prediction options

        Returns:
            Dictionary containing prediction results with the following structure:
            {
                "annotations": [...],
                "model_type": "object_detection",
                "metadata": {...}
            }
        """
        pass

    @abstractmethod
    async def predict_batch(
        self, images: List[Image.Image], **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Run inference on multiple images.

        Args:
            images: List of PIL Image objects
            **kwargs: Additional prediction options

        Returns:
            List of prediction result dictionaries
        """
        pass

    @property
    @abstractmethod
    def model_type(self) -> str:
        """Return model type identifier (e.g., 'object_detection', 'classification')."""
        pass

    @property
    @abstractmethod
    def backend_name(self) -> str:
        """Return backend name (e.g., 'onnx', 'pytorch', 'llm')."""
        pass

    @property
    def is_loaded(self) -> bool:
        """Check if the model is loaded and ready for inference."""
        return self._is_loaded

    def _validate_image(self, image: Image.Image) -> None:
        """
        Validate image before inference.

        Args:
            image: PIL Image to validate

        Raises:
            ValueError: If image is invalid
        """
        if image is None:
            raise ValueError("Image cannot be None")

        if not isinstance(image, Image.Image):
            raise ValueError(f"Expected PIL Image, got {type(image)}")

        # Check image dimensions
        width, height = image.size
        if width <= 0 or height <= 0:
            raise ValueError(f"Invalid image dimensions: {width}x{height}")

    def _preprocess_image(
        self,
        image: Image.Image,
        target_size: Optional[tuple] = None,
        normalize: bool = True,
    ) -> Image.Image:
        """
        Preprocess image for inference.

        Args:
            image: Input image
            target_size: Target size (width, height) for resizing
            normalize: Whether to normalize pixel values

        Returns:
            Preprocessed image
        """
        # Convert to RGB if necessary
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Resize if target size specified
        if target_size:
            image = image.resize(target_size, Image.Resampling.LANCZOS)

        return image

    async def warmup(self, input_size: tuple = (640, 480)) -> float:
        """
        Run a warmup inference to initialize internal buffers.

        Args:
            input_size: Size of dummy input image

        Returns:
            Time taken for warmup in milliseconds
        """
        import time

        dummy_image = Image.new("RGB", input_size, color="white")

        start_time = time.time()
        try:
            await self.predict(dummy_image)
            elapsed_ms = (time.time() - start_time) * 1000
            self.logger.info(f"Warmup completed in {elapsed_ms:.2f}ms")
            return elapsed_ms
        except Exception as e:
            self.logger.warning(f"Warmup failed: {e}")
            return -1.0
