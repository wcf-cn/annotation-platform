"""Pydantic schemas for prediction endpoints."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class AnnotationType(str, Enum):
    """Supported annotation types."""

    BBOX = "bbox"
    POLYGON = "polygon"
    KEYPOINT = "keypoint"
    CLASSIFICATION = "classification"


class ModelType(str, Enum):
    """Supported model types."""

    OBJECT_DETECTION = "object_detection"
    CLASSIFICATION = "classification"
    KEYPOINT_DETECTION = "keypoint_detection"
    SEMANTIC_SEGMENTATION = "semantic_segmentation"
    INSTANCE_SEGMENTATION = "instance_segmentation"
    MULTI_PURPOSE = "multi_purpose"


class ModelBackend(str, Enum):
    """Supported model backends."""

    LLM = "llm"
    ONNX = "onnx"
    PYTORCH = "pytorch"


class ModelStatus(str, Enum):
    """Model status in registry."""

    LOADING = "loading"
    READY = "ready"
    ERROR = "error"
    UNLOADING = "unloading"


# --- Annotation Data Schemas ---


class BBoxData(BaseModel):
    """Bounding box annotation data."""

    x: float = Field(..., ge=0, description="X coordinate of top-left corner")
    y: float = Field(..., ge=0, description="Y coordinate of top-left corner")
    width: float = Field(..., gt=0, description="Width of bounding box")
    height: float = Field(..., gt=0, description="Height of bounding box")


class PolygonData(BaseModel):
    """Polygon annotation data."""

    points: List[List[float]] = Field(
        ...,
        min_length=3,
        description="List of [x, y] coordinate pairs forming the polygon",
    )


class KeypointData(BaseModel):
    """Single keypoint annotation data."""

    x: float = Field(..., description="X coordinate")
    y: float = Field(..., description="Y coordinate")
    visibility: int = Field(
        2,
        ge=0,
        le=2,
        description="0: not labeled, 1: labeled but not visible, 2: labeled and visible",
    )
    label: Optional[str] = Field(None, description="Keypoint label (e.g., 'nose', 'left_eye')")


class KeypointsData(BaseModel):
    """Multiple keypoints annotation data."""

    points: List[KeypointData] = Field(..., description="List of keypoints")


class ClassificationData(BaseModel):
    """Classification annotation data."""

    labels: List[str] = Field(..., description="List of predicted labels")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Overall confidence")


# --- Prediction Schemas ---


class PredictionAnnotation(BaseModel):
    """Single prediction annotation."""

    type: AnnotationType
    label: str
    confidence: float = Field(..., ge=0, le=1)
    data: Union[BBoxData, PolygonData, KeypointsData, ClassificationData, Dict[str, Any]]
    attributes: Optional[Dict[str, Any]] = None


class PredictionResult(BaseModel):
    """Result of a single image prediction."""

    model_id: str
    model_type: ModelType
    annotations: List[PredictionAnnotation]
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    metadata: Optional[Dict[str, Any]] = None


# --- Request Schemas ---


class PredictRequest(BaseModel):
    """Request for single image prediction."""

    model_id: str = Field(..., description="Model ID to use for prediction")
    image: str = Field(
        ...,
        description="Base64 encoded image data (with or without data URI prefix)",
    )
    options: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional prediction options (e.g., confidence threshold)",
    )


class BatchPredictRequest(BaseModel):
    """Request for batch prediction."""

    model_id: str = Field(..., description="Model ID to use for prediction")
    images: List[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="List of base64 encoded images",
    )
    options: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional prediction options",
    )


class BatchPredictResponse(BaseModel):
    """Response for batch prediction."""

    model_id: str
    results: List[PredictionResult]
    total_processing_time_ms: float


# --- Model Registry Schemas ---


class ModelConfig(BaseModel):
    """Model configuration for registration."""

    name: str = Field(..., min_length=1, max_length=100)
    backend: ModelBackend
    model_type: ModelType
    supported_types: List[AnnotationType] = Field(
        default_factory=list,
        description="Supported annotation types",
    )
    config: Dict[str, Any] = Field(
        default_factory=dict,
        description="Backend-specific configuration",
    )
    description: Optional[str] = None
    version: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class ModelMetadata(ModelConfig):
    """Full model metadata including status."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: ModelStatus = ModelStatus.LOADING
    file_path: Optional[str] = None  # Path in MinIO
    file_size: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_used: Optional[datetime] = None
    load_time_ms: Optional[float] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class ModelRegisterRequest(BaseModel):
    """Request to register a new model."""

    name: str
    backend: ModelBackend
    model_type: ModelType
    file_path: Optional[str] = Field(
        None,
        description="Path to model file in MinIO (for ONNX/PyTorch)",
    )
    supported_types: List[AnnotationType] = Field(default_factory=list)
    config: Dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None
    version: Optional[str] = None
    tags: List[str] = Field(default_factory=list)

    # LLM-specific config
    llm_provider: Optional[str] = Field(
        None,
        description="LLM provider: 'openai' or 'anthropic'",
    )
    model_name: Optional[str] = Field(
        None,
        description="Model name (e.g., 'gpt-4-vision-preview', 'claude-3-opus')",
    )


class ModelResponse(BaseModel):
    """Response for model operations."""

    id: str
    name: str
    backend: ModelBackend
    model_type: ModelType
    status: ModelStatus
    supported_types: List[AnnotationType]
    description: Optional[str] = None
    version: Optional[str] = None
    tags: List[str]
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None


class ModelListResponse(BaseModel):
    """Response for listing models."""

    models: List[ModelResponse]
    total: int


# --- Health Check Schemas ---


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str
    gpu_enabled: bool
    redis_connected: bool
    minio_connected: bool
    models_loaded: int
