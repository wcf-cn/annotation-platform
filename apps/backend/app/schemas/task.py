import uuid
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel


# Task Schemas
class TaskBase(BaseModel):
    name: str
    description: Optional[str] = None
    priority: int = 0
    due_date: Optional[datetime] = None
    metadata: Optional[dict[str, Any]] = None


class TaskCreate(TaskBase):
    project_id: uuid.UUID
    assignee_id: Optional[uuid.UUID] = None
    reviewer_id: Optional[uuid.UUID] = None
    image_ids: List[uuid.UUID] = []


class TaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    assignee_id: Optional[uuid.UUID] = None
    reviewer_id: Optional[uuid.UUID] = None
    status: Optional[str] = None
    priority: Optional[int] = None
    due_date: Optional[datetime] = None
    metadata: Optional[dict[str, Any]] = None


class TaskImageResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    image_id: uuid.UUID
    order: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class TaskResponse(TaskBase):
    id: uuid.UUID
    project_id: uuid.UUID
    assignee_id: Optional[uuid.UUID] = None
    reviewer_id: Optional[uuid.UUID] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskDetailResponse(TaskResponse):
    task_images: List[TaskImageResponse] = []


# Image Schemas
class ImageBase(BaseModel):
    original_filename: str


class ImageCreate(BaseModel):
    pass  # Upload handled separately


class ImageResponse(BaseModel):
    id: uuid.UUID
    filename: str
    original_filename: str
    file_size: int
    width: int
    height: int
    format: str
    uploaded_by: Optional[uuid.UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ImageDetailResponse(ImageResponse):
    metadata: Optional[dict[str, Any]] = None


# Annotation Schemas
class AnnotationDataBase(BaseModel):
    """Base for annotation data - extended by specific types"""
    pass


class BBoxData(AnnotationDataBase):
    """Bounding box annotation data"""
    x: float
    y: float
    width: float
    height: float


class PolygonData(AnnotationDataBase):
    """Polygon annotation data"""
    points: List[List[float]]  # [[x1, y1], [x2, y2], ...]


class KeypointData(AnnotationDataBase):
    """Keypoint annotation data"""
    x: float
    y: float
    visibility: int = 2  # 0: not labeled, 1: labeled but not visible, 2: labeled and visible


class ClassificationData(AnnotationDataBase):
    """Classification annotation data"""
    value: str


class AnnotationBase(BaseModel):
    image_id: uuid.UUID
    annotation_type: str  # bbox, polygon, keypoint, classification
    data: dict[str, Any]
    label_id: Optional[uuid.UUID] = None
    task_id: Optional[uuid.UUID] = None
    attributes: Optional[dict[str, Any]] = None
    confidence: Optional[float] = None
    parent_id: Optional[uuid.UUID] = None


class AnnotationCreate(AnnotationBase):
    pass


class AnnotationUpdate(BaseModel):
    data: Optional[dict[str, Any]] = None
    label_id: Optional[uuid.UUID] = None
    attributes: Optional[dict[str, Any]] = None
    is_reviewed: Optional[bool] = None
    review_status: Optional[str] = None


class AnnotationResponse(AnnotationBase):
    id: uuid.UUID
    annotator_id: Optional[uuid.UUID] = None
    is_reviewed: bool
    reviewed_by: Optional[uuid.UUID] = None
    reviewed_at: Optional[datetime] = None
    review_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
