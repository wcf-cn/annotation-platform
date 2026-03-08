import uuid
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel


class LabelCreate(BaseModel):
    name: str
    color: Optional[str] = None
    attributes: Optional[dict[str, Any]] = None


class LabelCategoryCreate(BaseModel):
    name: str
    type: str
    color: str = "#FF0000"
    labels: List[LabelCreate] = []


class LabelCategoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    type: str
    color: str
    created_at: datetime

    class Config:
        from_attributes = True


class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    annotation_types: List[str]
    label_schema: dict[str, Any]


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    annotation_types: Optional[List[str]] = None
    label_schema: Optional[dict[str, Any]] = None
    status: Optional[str] = None


class ProjectResponse(ProjectBase):
    id: uuid.UUID
    creator_id: uuid.UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectStats(BaseModel):
    """Project statistics for detail view"""
    task_count: int = 0
    image_count: int = 0
    annotation_count: int = 0
    pending_review_count: int = 0


class ProjectDetailResponse(ProjectResponse):
    label_categories: List[LabelCategoryResponse] = []
    stats: Optional[ProjectStats] = None
