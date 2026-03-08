"""ONNX Runtime backend for model inference."""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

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


class ONNXBackend(BaseBackend):
    """
    ONNX Runtime backend for model inference.

    Supports:
    - Object detection models (YOLO-style outputs)
    - Classification models
    - Keypoint detection models
    - Segmentation models

    Features:
    - GPU acceleration when available
    - Batch inference
    - Configurable input preprocessing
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

        # Model type inference
        self._model_type = config.get("model_type", ModelType.OBJECT_DETECTION)

        # ONNX session
        self._session = None
        self._input_name = None
        self._output_names = None

    @property
    def model_type(self) -> str:
        return self._model_type

    @property
    def backend_name(self) -> str:
        return "onnx"

    async def load(self, model_path: Optional[str] = None) -> None:
        """Load ONNX model from file."""
        import onnxruntime as ort

        if not model_path:
            raise ValueError("model_path is required for ONNX backend")

        # Check if file exists
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")

        try:
            # Configure session options
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

            # Configure execution provider
            providers = ["CPUExecutionProvider"]
            if settings.use_gpu:
                providers.insert(0, "CUDAExecutionProvider")
                self.logger.info("Using GPU acceleration for ONNX inference")

            # Create session
            self._session = ort.InferenceSession(
                str(path),
                sess_options=sess_options,
                providers=providers,
            )

            # Get input/output info
            self._input_name = self._session.get_inputs()[0].name
            self._output_names = [output.name for output in self._session.get_outputs()]

            # Infer model type from output shapes
            self._infer_model_type()

            self._is_loaded = True
            self.logger.info(
                f"ONNX model loaded: {model_path}, "
                f"input={self._input_name}, outputs={self._output_names}"
            )

        except Exception as e:
            self.logger.error(f"Failed to load ONNX model: {e}")
            raise RuntimeError(f"Failed to load ONNX model: {e}")

    def _infer_model_type(self):
        """Infer model type from output shapes."""
        output_shapes = [output.shape for output in self._session.get_outputs()]

        # Simple heuristics for common model types
        # YOLO-style: (batch, num_detections, 5+num_classes) or (batch, 5+num_classes, num_detections)
        # Classification: (batch, num_classes)
        # Segmentation: (batch, num_classes, height, width)

        for shape in output_shapes:
            if len(shape) == 2:
                # Could be classification or flattened detection
                if shape[1] < 100:  # Likely classification
                    self._model_type = ModelType.CLASSIFICATION
                else:
                    self._model_type = ModelType.OBJECT_DETECTION
            elif len(shape) == 3:
                # Detection output
                self._model_type = ModelType.OBJECT_DETECTION
            elif len(shape) == 4:
                # Segmentation output
                self._model_type = ModelType.SEMANTIC_SEGMENTATION

    async def unload(self) -> None:
        """Unload ONNX model."""
        if self._session:
            del self._session
            self._session = None
        self._is_loaded = False
        self.logger.info("ONNX model unloaded")

    async def predict(self, image: Image.Image, **kwargs) -> Dict[str, Any]:
        """Run inference on a single image."""
        self._validate_image(image)
        start_time = time.time()

        # Get prediction options
        confidence_threshold = kwargs.get("confidence_threshold", self.confidence_threshold)
        iou_threshold = kwargs.get("iou_threshold", self.iou_threshold)
        labels = kwargs.get("labels", self.labels)

        # Preprocess image
        input_tensor, original_size, scale = self._preprocess(image)

        # Run inference (in thread pool for async)
        outputs = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self._session.run(self._output_names, {self._input_name: input_tensor}),
        )

        # Postprocess outputs
        annotations = self._postprocess(
            outputs,
            original_size=original_size,
            scale=scale,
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
                "iou_threshold": iou_threshold,
            },
        }

    async def predict_batch(
        self, images: List[Image.Image], **kwargs
    ) -> List[Dict[str, Any]]:
        """Run inference on multiple images with true batch processing."""
        if not images:
            return []

        # Get prediction options
        confidence_threshold = kwargs.get("confidence_threshold", self.confidence_threshold)
        iou_threshold = kwargs.get("iou_threshold", self.iou_threshold)
        labels = kwargs.get("labels", self.labels)

        # Preprocess all images
        preprocessed = []
        original_sizes = []
        scales = []
        for image in images:
            self._validate_image(image)
            input_tensor, original_size, scale = self._preprocess(image)
            preprocessed.append(input_tensor)
            original_sizes.append(original_size)
            scales.append(scale)

        # Stack into batch tensor
        batch_tensor = np.vstack(preprocessed)
        start_time = time.time()

        # Run batch inference (in thread pool for async)
        outputs = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self._session.run(self._output_names, {self._input_name: batch_tensor}),
        )

        elapsed_ms = (time.time() - start_time) * 1000
        self.logger.info(f"Batch inference completed: {len(images)} images in {elapsed_ms:.2f}ms")

        # Postprocess each result
        results = []
        for i in range(len(images)):
            # Extract outputs for this image
            image_outputs = [output[i:i+1] for output in outputs]

            annotations = self._postprocess(
                image_outputs,
                original_size=original_sizes[i],
                scale=scales[i],
                confidence_threshold=confidence_threshold,
                iou_threshold=iou_threshold,
                labels=labels,
            )

            results.append({
                "annotations": annotations,
                "model_type": self._model_type,
                "metadata": {
                    "input_size": self.input_size,
                    "confidence_threshold": confidence_threshold,
                    "iou_threshold": iou_threshold,
                },
            })

        return results

    def _preprocess(
        self, image: Image.Image
    ) -> Tuple[np.ndarray, Tuple[int, int], Tuple[float, float]]:
        """
        Preprocess image for ONNX inference.

        Returns:
            Tuple of (input_tensor, original_size, scale_factors)
        """
        original_size = image.size  # (width, height)

        # Convert to RGB
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Resize with letterboxing
        image_resized, scale = self._letterbox(image, self.input_size)

        # Convert to numpy array
        image_np = np.array(image_resized, dtype=np.float32)

        # Normalize
        image_np = image_np / 255.0
        mean = np.array(self.normalize_mean, dtype=np.float32)
        std = np.array(self.normalize_std, dtype=np.float32)
        image_np = (image_np - mean) / std

        # HWC to CHW
        image_np = image_np.transpose(2, 0, 1)

        # Add batch dimension
        input_tensor = np.expand_dims(image_np, axis=0)

        return input_tensor, original_size, scale

    def _letterbox(
        self, image: Image.Image, target_size: Tuple[int, int]
    ) -> Tuple[Image.Image, Tuple[float, float]]:
        """
        Resize image with letterboxing to maintain aspect ratio.

        Returns:
            Tuple of (resized_image, scale_factors)
        """
        target_width, target_height = target_size
        orig_width, orig_height = image.size

        # Calculate scale
        scale = min(target_width / orig_width, target_height / orig_height)
        new_width = int(orig_width * scale)
        new_height = int(orig_height * scale)

        # Resize
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # Create letterboxed image
        letterboxed = Image.new("RGB", (target_width, target_height), (114, 114, 114))
        pad_x = (target_width - new_width) // 2
        pad_y = (target_height - new_height) // 2
        letterboxed.paste(resized, (pad_x, pad_y))

        return letterboxed, (scale, scale)

    def _postprocess(
        self,
        outputs: List[np.ndarray],
        original_size: Tuple[int, int],
        scale: Tuple[float, float],
        confidence_threshold: float,
        iou_threshold: float,
        labels: List[str],
    ) -> List[PredictionAnnotation]:
        """Postprocess ONNX outputs into annotations."""
        annotations = []

        # Handle different output formats
        output = outputs[0]

        if self._model_type == ModelType.CLASSIFICATION:
            annotations = self._postprocess_classification(output, labels)
        elif self._model_type == ModelType.OBJECT_DETECTION:
            annotations = self._postprocess_detection(
                output, original_size, scale, confidence_threshold, iou_threshold, labels
            )
        elif self._model_type == ModelType.SEMANTIC_SEGMENTATION:
            annotations = self._postprocess_segmentation(output, original_size, labels)

        return annotations

    def _postprocess_classification(
        self, output: np.ndarray, labels: List[str]
    ) -> List[PredictionAnnotation]:
        """Process classification output."""
        # Get probabilities
        probs = output[0]  # Remove batch dimension
        if len(probs.shape) > 1:
            probs = probs.flatten()

        # Apply softmax if needed
        if np.max(probs) > 1.0 or np.min(probs) < 0.0:
            exp_probs = np.exp(probs - np.max(probs))
            probs = exp_probs / exp_probs.sum()

        # Get top predictions
        top_indices = np.argsort(probs)[::-1][:5]  # Top 5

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

    def _postprocess_detection(
        self,
        output: np.ndarray,
        original_size: Tuple[int, int],
        scale: Tuple[float, float],
        confidence_threshold: float,
        iou_threshold: float,
        labels: List[str],
    ) -> List[PredictionAnnotation]:
        """Process object detection output (YOLO-style)."""
        annotations = []

        # Handle different output shapes
        # YOLOv5/v8: (batch, num_detections, 4+num_classes) or (batch, 4+num_classes, num_detections)
        if len(output.shape) == 3:
            if output.shape[1] > output.shape[2]:
                output = output.transpose(0, 2, 1)

        detections = output[0]  # Remove batch dimension

        # Extract boxes and scores
        for detection in detections:
            if len(detection) < 5:
                continue

            # Get bbox coordinates (center_x, center_y, width, height)
            cx, cy, w, h = detection[:4]

            # Get class scores
            class_scores = detection[4:]
            class_id = np.argmax(class_scores)
            confidence = float(class_scores[class_id])

            if confidence < confidence_threshold:
                continue

            # Convert to corner coordinates
            x = (cx - w / 2) / scale[0]
            y = (cy - h / 2) / scale[1]
            w = w / scale[0]
            h = h / scale[1]

            # Clip to image bounds
            orig_w, orig_h = original_size
            x = max(0, min(x, orig_w))
            y = max(0, min(y, orig_h))
            w = max(0, min(w, orig_w - x))
            h = max(0, min(h, orig_h - y))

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

        # Apply NMS
        if iou_threshold > 0 and len(annotations) > 1:
            annotations = self._nms(annotations, iou_threshold)

        # Limit detections
        annotations = annotations[: self.max_detections]

        return annotations

    def _nms(
        self, annotations: List[PredictionAnnotation], iou_threshold: float
    ) -> List[PredictionAnnotation]:
        """Apply Non-Maximum Suppression."""
        if not annotations:
            return annotations

        # Get boxes and scores
        boxes = []
        scores = []
        for ann in annotations:
            data = ann.data
            boxes.append([data["x"], data["y"], data["x"] + data["width"], data["y"] + data["height"]])
            scores.append(ann.confidence)

        boxes = np.array(boxes)
        scores = np.array(scores)

        # Calculate areas
        areas = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])

        # Sort by score
        order = scores.argsort()[::-1]

        keep = []
        while order.size > 0:
            i = order[0]
            keep.append(i)

            if order.size == 1:
                break

            # Calculate IoU
            xx1 = np.maximum(boxes[i, 0], boxes[order[1:], 0])
            yy1 = np.maximum(boxes[i, 1], boxes[order[1:], 1])
            xx2 = np.minimum(boxes[i, 2], boxes[order[1:], 2])
            yy2 = np.minimum(boxes[i, 3], boxes[order[1:], 3])

            w = np.maximum(0, xx2 - xx1)
            h = np.maximum(0, yy2 - yy1)
            intersection = w * h

            iou = intersection / (areas[i] + areas[order[1:]] - intersection)

            # Keep boxes with IoU below threshold
            inds = np.where(iou <= iou_threshold)[0]
            order = order[inds + 1]

        return [annotations[i] for i in keep]

    def _postprocess_segmentation(
        self, output: np.ndarray, original_size: Tuple[int, int], labels: List[str]
    ) -> List[PredictionAnnotation]:
        """Process segmentation output with polygon extraction."""
        annotations = []

        # Handle different output formats
        # Output shape: (batch, num_classes, height, width) or (batch, height, width, num_classes)
        if len(output.shape) == 4:
            if output.shape[3] > output.shape[1]:
                # HWC format, transpose to CHW
                output = output.transpose(0, 3, 1, 2)

        # Get segmentation mask for first image in batch
        mask = output[0]  # Shape: (num_classes, height, width)

        # If single channel, it's a class map
        if len(mask.shape) == 2:
            class_mask = mask
        else:
            # Multi-class: take argmax to get class map
            class_mask = np.argmax(mask, axis=0)

        # Get unique classes (excluding background)
        unique_classes = np.unique(class_mask)
        if 0 in unique_classes:
            unique_classes = unique_classes[1:]  # Remove background

        for class_id in unique_classes:
            # Create binary mask for this class
            binary_mask = (class_mask == class_id).astype(np.uint8)

            # Resize to original size
            try:
                import cv2
                binary_mask_resized = cv2.resize(
                    binary_mask.astype(np.float32),
                    (original_size[0], original_size[1]),
                    interpolation=cv2.INTER_NEAREST,
                )
                binary_mask_resized = (binary_mask_resized > 0.5).astype(np.uint8)

                # Find contours
                contours, _ = cv2.findContours(
                    binary_mask_resized,
                    cv2.RETR_EXTERNAL,
                    cv2.CHAIN_APPROX_SIMPLE,
                )

                # Convert contours to polygons
                for contour in contours:
                    # Skip small contours
                    if cv2.contourArea(contour) < 100:
                        continue

                    # Simplify contour
                    epsilon = 0.005 * cv2.arcLength(contour, True)
                    approx = cv2.approxPolyDP(contour, epsilon, True)

                    # Need at least 3 points for a polygon
                    if len(approx) < 3:
                        continue

                    # Extract points
                    points = approx.reshape(-1, 2).tolist()

                    # Calculate confidence from mask
                    confidence = float(binary_mask_resized.sum() / (original_size[0] * original_size[1]))

                    label = labels[class_id] if class_id < len(labels) else f"class_{class_id}"

                    data = PolygonData(points=points)

                    annotations.append(
                        PredictionAnnotation(
                            type=AnnotationType.POLYGON,
                            label=label,
                            confidence=min(confidence * 10, 0.99),  # Scale up confidence
                            data=data.model_dump(),
                        )
                    )

            except ImportError:
                # Fallback without OpenCV: return bounding box
                rows = np.any(binary_mask, axis=1)
                cols = np.any(binary_mask, axis=0)
                if rows.any() and cols.any():
                    y_min, y_max = np.where(rows)[0][[0, -1]]
                    x_min, x_max = np.where(cols)[0][[0, -1]]

                    # Scale to original size
                    scale_x = original_size[0] / binary_mask.shape[1]
                    scale_y = original_size[1] / binary_mask.shape[0]

                    label = labels[class_id] if class_id < len(labels) else f"class_{class_id}"

                    data = BBoxData(
                        x=float(x_min * scale_x),
                        y=float(y_min * scale_y),
                        width=float((x_max - x_min) * scale_x),
                        height=float((y_max - y_min) * scale_y),
                    )

                    annotations.append(
                        PredictionAnnotation(
                            type=AnnotationType.BBOX,
                            label=label,
                            confidence=0.8,
                            data=data.model_dump(),
                        )
                    )

        return annotations
