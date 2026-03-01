"""PyTorch backend for model inference."""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from app.backends.base import BaseBackend
from app.core.config import settings
from app.schemas.prediction import (
    AnnotationType,
    BBoxData,
    ClassificationData,
    KeypointData,
    KeypointsData,
    ModelType,
    PolygonData,
    PredictionAnnotation,
)

logger = logging.getLogger(__name__)


class TorchBackend(BaseBackend):
    """
    PyTorch backend for model inference.

    Supports:
    - PyTorch models (.pt, .pth)
    - TorchScript models (.pt, .pth)
    - Object detection models (YOLO-style)
    - Classification models
    - Keypoint detection models

    Features:
    - GPU acceleration when available
    - Batch inference
    - Automatic mixed precision
    """

    def __init__(self, model_id: str, config: Dict[str, Any]):
        super().__init__(model_id, config)

        # Model configuration
        self.input_size = config.get("input_size", (640, 640))
        self.normalize_mean = config.get("normalize_mean", [0.485, 0.456, 0.406])
        self.normalize_std = config.get("normalize_std", [0.229, 0.224, 0.225])
        self.confidence_threshold = config.get("confidence_threshold", 0.25)
        self.iou_threshold = config.get("iou_threshold", 0.45)
        self.max_detections = config.get("max_detections", 100)
        self.labels = config.get("labels", [])
        self.use_amp = config.get("use_amp", False)  # Automatic mixed precision

        # Model type inference
        self._model_type = config.get("model_type", ModelType.OBJECT_DETECTION)

        # PyTorch model
        self._model = None
        self._device = None

    @property
    def model_type(self) -> str:
        return self._model_type

    @property
    def backend_name(self) -> str:
        return "pytorch"

    async def load(self, model_path: Optional[str] = None) -> None:
        """Load PyTorch model from file."""
        try:
            import torch
            import torchvision.transforms as T
        except ImportError:
            raise RuntimeError("PyTorch is not installed. Install with: pip install torch torchvision")

        if not model_path:
            raise ValueError("model_path is required for PyTorch backend")

        # Check if file exists
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")

        try:
            # Determine device
            if settings.use_gpu:
                self._device = torch.device(f"cuda:{settings.GPU_DEVICE_ID}")
                self.logger.info(f"Using GPU: {torch.cuda.get_device_name(self._device)}")
            else:
                self._device = torch.device("cpu")
                self.logger.info("Using CPU for PyTorch inference")

            # Load model
            # Try TorchScript first, then regular PyTorch
            try:
                self._model = torch.jit.load(str(path), map_location=self._device)
                self.logger.info("Loaded TorchScript model")
            except Exception:
                # Try loading as regular PyTorch model
                self._model = torch.load(str(path), map_location=self._device)
                if hasattr(self._model, "eval"):
                    self._model.eval()
                self.logger.info("Loaded PyTorch model")

            self._model.to(self._device)
            self._model.eval()

            # Setup transforms
            self._transform = T.Compose(
                [
                    T.Resize(self.input_size),
                    T.ToTensor(),
                    T.Normalize(mean=self.normalize_mean, std=self.normalize_std),
                ]
            )

            self._is_loaded = True
            self.logger.info(f"PyTorch model loaded: {model_path}")

        except Exception as e:
            self.logger.error(f"Failed to load PyTorch model: {e}")
            raise RuntimeError(f"Failed to load PyTorch model: {e}")

    async def unload(self) -> None:
        """Unload PyTorch model."""
        if self._model:
            del self._model
            self._model = None
            self._device = None
        self._is_loaded = False
        self.logger.info("PyTorch model unloaded")

    async def predict(self, image: Image.Image, **kwargs) -> Dict[str, Any]:
        """Run inference on a single image."""
        import torch

        self._validate_image(image)
        start_time = time.time()

        # Get prediction options
        confidence_threshold = kwargs.get("confidence_threshold", self.confidence_threshold)
        iou_threshold = kwargs.get("iou_threshold", self.iou_threshold)
        labels = kwargs.get("labels", self.labels)

        # Store original size
        original_size = image.size  # (width, height)

        # Preprocess image
        input_tensor = self._preprocess(image)

        # Run inference
        with torch.no_grad():
            if self.use_amp and self._device.type == "cuda":
                with torch.cuda.amp.autocast():
                    outputs = self._model(input_tensor)
            else:
                outputs = self._model(input_tensor)

        # Postprocess outputs
        annotations = self._postprocess(
            outputs,
            original_size=original_size,
            confidence_threshold=confidence_threshold,
            iou_threshold=iou_threshold,
            labels=labels,
        )

        elapsed_ms = (time.time() - start_time) * 1000

        return {
            "annotations": annotations,
            "model_type": self._model_type,
            "metadata": {
                "input_size": self.input_size,
                "confidence_threshold": confidence_threshold,
                "device": str(self._device),
            },
        }

    async def predict_batch(
        self, images: List[Image.Image], **kwargs
    ) -> List[Dict[str, Any]]:
        """Run inference on multiple images."""
        import torch

        if len(images) == 1:
            return [await self.predict(images[0], **kwargs)]

        start_time = time.time()

        # Get options
        confidence_threshold = kwargs.get("confidence_threshold", self.confidence_threshold)
        iou_threshold = kwargs.get("iou_threshold", self.iou_threshold)
        labels = kwargs.get("labels", self.labels)

        # Preprocess all images
        input_tensors = [self._preprocess(img) for img in images]
        batch_tensor = torch.cat(input_tensors, dim=0)

        # Run batch inference
        with torch.no_grad():
            if self.use_amp and self._device.type == "cuda":
                with torch.cuda.amp.autocast():
                    outputs = self._model(batch_tensor)
            else:
                outputs = self._model(batch_tensor)

        # Postprocess each output
        results = []
        for i, image in enumerate(images):
            output = outputs[i] if isinstance(outputs, (list, tuple)) else outputs[i : i + 1]
            annotations = self._postprocess(
                output,
                original_size=image.size,
                confidence_threshold=confidence_threshold,
                iou_threshold=iou_threshold,
                labels=labels,
            )
            results.append(
                {
                    "annotations": annotations,
                    "model_type": self._model_type,
                    "metadata": {
                        "input_size": self.input_size,
                        "confidence_threshold": confidence_threshold,
                    },
                }
            )

        return results

    def _preprocess(self, image: Image.Image):
        """Preprocess image for PyTorch inference."""
        import torch

        # Convert to RGB
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Apply transforms
        tensor = self._transform(image)

        # Add batch dimension
        tensor = tensor.unsqueeze(0)

        # Move to device
        tensor = tensor.to(self._device)

        return tensor

    def _postprocess(
        self,
        outputs: Any,
        original_size: Tuple[int, int],
        confidence_threshold: float,
        iou_threshold: float,
        labels: List[str],
    ) -> List[PredictionAnnotation]:
        """Postprocess PyTorch outputs into annotations."""
        import torch

        annotations = []

        # Handle different output types
        if isinstance(outputs, dict):
            # Handle dict output (common in detection models)
            if "boxes" in outputs and "scores" in outputs:
                annotations = self._postprocess_detection_dict(
                    outputs, original_size, confidence_threshold, labels
                )
            elif "logits" in outputs:
                annotations = self._postprocess_classification(
                    outputs["logits"], labels
                )
        elif isinstance(outputs, torch.Tensor):
            if outputs.dim() == 2:
                # Classification: (batch, num_classes)
                annotations = self._postprocess_classification(outputs, labels)
            elif outputs.dim() == 3:
                # Detection: (batch, num_detections, 4+num_classes)
                annotations = self._postprocess_detection_tensor(
                    outputs, original_size, confidence_threshold, iou_threshold, labels
                )

        return annotations

    def _postprocess_classification(
        self, output, labels: List[str]
    ) -> List[PredictionAnnotation]:
        """Process classification output."""
        import torch
        import torch.nn.functional as F

        # Get probabilities
        probs = F.softmax(output, dim=-1)
        probs = probs.squeeze().cpu().numpy()

        if probs.ndim == 0:
            probs = np.array([probs])

        # Get top predictions
        top_indices = np.argsort(probs)[::-1][:5]

        annotations = []
        for idx in top_indices:
            confidence = float(probs[idx])
            if confidence < self.confidence_threshold:
                continue

            label = labels[idx] if idx < len(labels) else f"class_{idx}"
            data = ClassificationData(labels=[label], confidence=confidence)

            annotations.append(
                PredictionAnnotation(
                    type=AnnotationType.CLASSIFICATION,
                    label=label,
                    confidence=confidence,
                    data=data.model_dump(),
                )
            )

        return annotations

    def _postprocess_detection_dict(
        self,
        outputs: dict,
        original_size: Tuple[int, int],
        confidence_threshold: float,
        labels: List[str],
    ) -> List[PredictionAnnotation]:
        """Process detection dict output (Faster R-CNN style)."""
        import torch

        annotations = []

        boxes = outputs["boxes"].cpu().numpy()
        scores = outputs["scores"].cpu().numpy()
        class_ids = outputs.get("labels", torch.arange(len(boxes))).cpu().numpy()

        for box, score, class_id in zip(boxes, scores, class_ids):
            if score < confidence_threshold:
                continue

            x, y, x2, y2 = box
            w = x2 - x
            h = y2 - y

            label = labels[class_id] if class_id < len(labels) else f"class_{class_id}"

            data = BBoxData(x=float(x), y=float(y), width=float(w), height=float(h))

            annotations.append(
                PredictionAnnotation(
                    type=AnnotationType.BBOX,
                    label=label,
                    confidence=float(score),
                    data=data.model_dump(),
                )
            )

        return annotations[: self.max_detections]

    def _postprocess_detection_tensor(
        self,
        output,
        original_size: Tuple[int, int],
        confidence_threshold: float,
        iou_threshold: float,
        labels: List[str],
    ) -> List[PredictionAnnotation]:
        """Process detection tensor output (YOLO style)."""
        import torch

        annotations = []

        # Remove batch dimension
        detections = output.squeeze(0).cpu().numpy()

        for detection in detections:
            if len(detection) < 5:
                continue

            # Get coordinates and scores
            cx, cy, w, h = detection[:4]
            class_scores = detection[4:]

            class_id = np.argmax(class_scores)
            confidence = float(class_scores[class_id])

            if confidence < confidence_threshold:
                continue

            # Convert center to corner
            x = cx - w / 2
            y = cy - h / 2

            # Scale to original size
            orig_w, orig_h = original_size
            scale_x = orig_w / self.input_size[0]
            scale_y = orig_h / self.input_size[1]

            x *= scale_x
            y *= scale_y
            w *= scale_x
            h *= scale_y

            label = labels[class_id] if class_id < len(labels) else f"class_{class_id}"

            data = BBoxData(x=float(x), y=float(y), width=float(w), height=float(h))

            annotations.append(
                PredictionAnnotation(
                    type=AnnotationType.BBOX,
                    label=label,
                    confidence=confidence,
                    data=data.model_dump(),
                )
            )

        return annotations[: self.max_detections]
