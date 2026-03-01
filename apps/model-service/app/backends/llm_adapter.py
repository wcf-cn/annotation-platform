"""LLM Vision API adapter for pre-annotation."""

import asyncio
import base64
import io
import json
import logging
import re
import time
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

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


# System prompts for structured output
STRUCTURED_PROMPT_TEMPLATE = """You are an image annotation assistant. Analyze this image and identify all objects.

Return your response as a valid JSON array with the following format:
[
  {{
    "label": "object_name",
    "bbox": [x, y, width, height],
    "confidence": 0.95
  }}
]

Rules:
- bbox coordinates should be in pixels, relative to the original image size
- x, y are the top-left corner coordinates
- confidence should be between 0 and 1
- If the annotation type should be polygon or keypoint, use "points" instead of "bbox"
- For polygons: "points": [[x1, y1], [x2, y2], ...]
- For keypoints: "points": [{{"x": x, "y": y, "label": "name"}}, ...]

Image size: {width}x{height} pixels
Target labels: {labels}
Annotation type: {annotation_type}

Return ONLY the JSON array, no other text."""

NATURAL_LANGUAGE_PROMPT_TEMPLATE = """You are an image annotation assistant. Analyze this image and describe all objects you can identify.

For each object, provide:
1. What it is (label)
2. Where it is located (describe position relative to image: top-left, center, bottom-right, etc.)
3. Approximate size (small, medium, large portion of image)
4. Your confidence level (high, medium, low)

Image size: {width}x{height} pixels
Target labels (if specified): {labels}

Provide a clear, structured description that can be converted to annotations."""


class LLMAdapter(BaseBackend):
    """
    LLM Vision API adapter for image annotation.

    Supports:
    - OpenAI GPT-4 Vision
    - Anthropic Claude Vision

    Can extract:
    - Bounding boxes
    - Polygons
    - Keypoints
    - Classification labels
    """

    def __init__(self, model_id: str, config: Dict[str, Any]):
        super().__init__(model_id, config)

        self.provider = config.get("llm_provider", "openai")
        self.model_name = config.get(
            "model_name",
            "gpt-4o" if self.provider == "openai" else "claude-3-opus-20240229",
        )
        self.annotation_type = config.get("annotation_type", "bbox")
        self.target_labels = config.get("labels", [])
        self.output_mode = config.get("output_mode", "structured")  # structured or natural
        self.confidence_threshold = config.get("confidence_threshold", 0.5)
        self.max_retries = config.get("max_retries", 3)
        self.retry_delay = config.get("retry_delay", 1.0)

        self._client = None
        self._model_type = self._determine_model_type()

    def _determine_model_type(self) -> str:
        """Determine model type based on annotation type."""
        type_mapping = {
            "bbox": ModelType.OBJECT_DETECTION,
            "polygon": ModelType.INSTANCE_SEGMENTATION,
            "keypoint": ModelType.KEYPOINT_DETECTION,
            "classification": ModelType.CLASSIFICATION,
        }
        return type_mapping.get(self.annotation_type, ModelType.MULTI_PURPOSE)

    @property
    def model_type(self) -> str:
        return self._model_type

    @property
    def backend_name(self) -> str:
        return "llm"

    async def load(self, model_path: Optional[str] = None) -> None:
        """Initialize the LLM client."""
        try:
            if self.provider == "openai":
                from openai import AsyncOpenAI

                api_key = settings.OPENAI_API_KEY
                if not api_key:
                    raise ValueError("OPENAI_API_KEY not configured")

                self._client = AsyncOpenAI(api_key=api_key)
                self.logger.info(f"OpenAI client initialized for model {self.model_name}")

            elif self.provider == "anthropic":
                from anthropic import AsyncAnthropic

                api_key = settings.ANTHROPIC_API_KEY
                if not api_key:
                    raise ValueError("ANTHROPIC_API_KEY not configured")

                self._client = AsyncAnthropic(api_key=api_key)
                self.logger.info(f"Anthropic client initialized for model {self.model_name}")

            else:
                raise ValueError(f"Unsupported LLM provider: {self.provider}")

            self._is_loaded = True

        except ImportError as e:
            self.logger.error(f"Failed to import LLM SDK: {e}")
            raise RuntimeError(f"LLM SDK not installed: {e}")

    async def unload(self) -> None:
        """Close the LLM client."""
        if self._client:
            if hasattr(self._client, "close"):
                await self._client.close()
            self._client = None
        self._is_loaded = False

    async def predict(self, image: Image.Image, **kwargs) -> Dict[str, Any]:
        """
        Run inference on a single image using LLM Vision API.
        """
        self._validate_image(image)
        start_time = time.time()

        # Get image dimensions
        width, height = image.size

        # Encode image to base64
        image_base64 = self._encode_image(image)

        # Build prompt
        annotation_type = kwargs.get("annotation_type", self.annotation_type)
        labels = kwargs.get("labels", self.target_labels)
        output_mode = kwargs.get("output_mode", self.output_mode)

        prompt = self._build_prompt(
            width=width,
            height=height,
            labels=labels,
            annotation_type=annotation_type,
            output_mode=output_mode,
        )

        # Call LLM API
        response_text = await self._call_llm_with_retry(image_base64, prompt)

        # Parse response
        annotations = self._parse_response(
            response_text,
            image_size=(width, height),
            output_mode=output_mode,
        )

        elapsed_ms = (time.time() - start_time) * 1000

        return {
            "annotations": annotations,
            "model_type": self._model_type,
            "metadata": {
                "provider": self.provider,
                "model_name": self.model_name,
                "output_mode": output_mode,
            },
        }

    async def predict_batch(
        self, images: List[Image.Image], **kwargs
    ) -> List[Dict[str, Any]]:
        """Run inference on multiple images."""
        results = []
        for image in images:
            result = await self.predict(image, **kwargs)
            results.append(result)
        return results

    def _encode_image(self, image: Image.Image) -> str:
        """Encode image to base64 string."""
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def _build_prompt(
        self,
        width: int,
        height: int,
        labels: List[str],
        annotation_type: str,
        output_mode: str,
    ) -> str:
        """Build the prompt for the LLM."""
        labels_str = ", ".join(labels) if labels else "any objects"

        if output_mode == "structured":
            return STRUCTURED_PROMPT_TEMPLATE.format(
                width=width,
                height=height,
                labels=labels_str,
                annotation_type=annotation_type,
            )
        else:
            return NATURAL_LANGUAGE_PROMPT_TEMPLATE.format(
                width=width,
                height=height,
                labels=labels_str,
            )

    async def _call_llm_with_retry(self, image_base64: str, prompt: str) -> str:
        """Call LLM API with retry logic."""
        last_error = None

        for attempt in range(self.max_retries):
            try:
                return await self._call_llm(image_base64, prompt)
            except Exception as e:
                last_error = e
                self.logger.warning(
                    f"LLM API call failed (attempt {attempt + 1}/{self.max_retries}): {e}"
                )
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (2**attempt))

        raise RuntimeError(f"LLM API call failed after {self.max_retries} attempts: {last_error}")

    async def _call_llm(self, image_base64: str, prompt: str) -> str:
        """Make the actual LLM API call."""
        if self.provider == "openai":
            return await self._call_openai(image_base64, prompt)
        elif self.provider == "anthropic":
            return await self._call_anthropic(image_base64, prompt)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

    async def _call_openai(self, image_base64: str, prompt: str) -> str:
        """Call OpenAI GPT-4 Vision API."""
        response = await self._client.chat.completions.create(
            model=self.model_name,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_base64}",
                                "detail": "high",
                            },
                        },
                    ],
                }
            ],
            max_tokens=4096,
        )
        return response.choices[0].message.content

    async def _call_anthropic(self, image_base64: str, prompt: str) -> str:
        """Call Anthropic Claude Vision API."""
        response = await self._client.messages.create(
            model=self.model_name,
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_base64,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        )
        return response.content[0].text

    def _parse_response(
        self,
        response_text: str,
        image_size: Tuple[int, int],
        output_mode: str,
    ) -> List[PredictionAnnotation]:
        """Parse LLM response into annotations."""
        if output_mode == "structured":
            return self._parse_json_response(response_text)
        else:
            return self._parse_natural_language(response_text, image_size)

    def _parse_json_response(self, text: str) -> List[PredictionAnnotation]:
        """Parse structured JSON response from LLM."""
        annotations = []

        # Try to extract JSON from the response
        try:
            # First, try to parse the entire text as JSON
            data = json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON array in the text
            json_match = re.search(r"\[[\s\S]*\]", text)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                except json.JSONDecodeError:
                    self.logger.warning("Failed to parse JSON from LLM response")
                    return annotations
            else:
                self.logger.warning("No JSON found in LLM response")
                return annotations

        if not isinstance(data, list):
            data = [data]

        for item in data:
            try:
                annotation = self._parse_annotation_item(item)
                if annotation:
                    annotations.append(annotation)
            except Exception as e:
                self.logger.warning(f"Failed to parse annotation item: {e}")
                continue

        return annotations

    def _parse_annotation_item(self, item: Dict[str, Any]) -> Optional[PredictionAnnotation]:
        """Parse a single annotation item from LLM response."""
        label = item.get("label", "unknown")
        confidence = float(item.get("confidence", 0.8))

        # Determine annotation type and parse data
        if "bbox" in item:
            bbox = item["bbox"]
            if len(bbox) == 4:
                data = BBoxData(x=bbox[0], y=bbox[1], width=bbox[2], height=bbox[3])
                return PredictionAnnotation(
                    type=AnnotationType.BBOX,
                    label=label,
                    confidence=confidence,
                    data=data.model_dump(),
                )

        elif "points" in item:
            points = item["points"]
            # Check if it's keypoints (dict format) or polygon (list format)
            if points and isinstance(points[0], dict):
                # Keypoints
                kp_data = KeypointsData(
                    points=[
                        KeypointData(
                            x=p.get("x", 0),
                            y=p.get("y", 0),
                            visibility=p.get("visibility", 2),
                            label=p.get("label"),
                        )
                        for p in points
                    ]
                )
                return PredictionAnnotation(
                    type=AnnotationType.KEYPOINT,
                    label=label,
                    confidence=confidence,
                    data=kp_data.model_dump(),
                )
            else:
                # Polygon
                data = PolygonData(points=points)
                return PredictionAnnotation(
                    type=AnnotationType.POLYGON,
                    label=label,
                    confidence=confidence,
                    data=data.model_dump(),
                )

        elif "labels" in item:
            # Classification
            data = ClassificationData(
                labels=item["labels"] if isinstance(item["labels"], list) else [item["labels"]],
                confidence=confidence,
            )
            return PredictionAnnotation(
                type=AnnotationType.CLASSIFICATION,
                label=label,
                confidence=confidence,
                data=data.model_dump(),
            )

        return None

    def _parse_natural_language(
        self, text: str, image_size: Tuple[int, int]
    ) -> List[PredictionAnnotation]:
        """Parse natural language description into annotations."""
        annotations = []
        width, height = image_size

        # Simple heuristic parsing
        # Look for patterns like "a [label] in the [position]"
        patterns = [
            r"a\s+(\w+)\s+(?:in|at|on)\s+(?:the\s+)?(\w+(?:\s+\w+)?)",
            r"(\w+)\s+(?:detected|found|visible)\s+(?:in|at)\s+(?:the\s+)?(\w+)",
            r"there\s+(?:is|are)\s+(?:a\s+)?(\w+)\s+(?:in|at)\s+(?:the\s+)?(\w+)",
        ]

        position_mapping = {
            "top-left": (0, 0, width // 3, height // 3),
            "top": (width // 4, 0, width // 2, height // 3),
            "top-right": (2 * width // 3, 0, width // 3, height // 3),
            "left": (0, height // 4, width // 3, height // 2),
            "center": (width // 4, height // 4, width // 2, height // 2),
            "right": (2 * width // 3, height // 4, width // 3, height // 2),
            "bottom-left": (0, 2 * height // 3, width // 3, height // 3),
            "bottom": (width // 4, 2 * height // 3, width // 2, height // 3),
            "bottom-right": (2 * width // 3, 2 * height // 3, width // 3, height // 3),
        }

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for label, position in matches:
                label = label.lower()
                position = position.lower()

                # Map position to bounding box
                if position in position_mapping:
                    x, y, w, h = position_mapping[position]
                    data = BBoxData(x=x, y=y, width=w, height=h)
                    annotations.append(
                        PredictionAnnotation(
                            type=AnnotationType.BBOX,
                            label=label,
                            confidence=0.6,  # Lower confidence for NL parsing
                            data=data.model_dump(),
                        )
                    )

        return annotations
