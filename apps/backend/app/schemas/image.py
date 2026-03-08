import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class ImageResponse(BaseModel):
    id: uuid.UUID
    filename: str
    original_filename: str
    file_size: int
    width: int
    height: int
    format: str
    project_id: uuid.UUID
    uploaded_by: Optional[uuid.UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ImageDetailResponse(ImageResponse):
    extra_data: Optional[dict[str, Any]] = None
