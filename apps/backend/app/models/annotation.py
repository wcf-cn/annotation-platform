import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.task import Task
    from app.models.image import Image
    from app.models.label import Label


class Annotation(Base):
    __tablename__ = "annotations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    image_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("images.id", ondelete="CASCADE")
    )
    task_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="SET NULL")
    )
    label_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("labels.id", ondelete="SET NULL")
    )
    annotator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    annotation_type: Mapped[str] = mapped_column(String(20), nullable=False)  # bbox, polygon, keypoint, classification

    # Annotation data (varies by type)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    # Confidence score (for pre-annotations)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Attributes and extra data
    attributes: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    extra_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)

    # Review status
    is_reviewed: Mapped[bool] = mapped_column(default=False)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    review_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # approved, rejected

    # Parent annotation (for inheritance)
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("annotations.id", ondelete="SET NULL")
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    image: Mapped["Image"] = relationship("Image", back_populates="annotations")
    task: Mapped[Optional["Task"]] = relationship("Task", back_populates="annotations")
    label: Mapped[Optional["Label"]] = relationship("Label")
    annotator: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[annotator_id], back_populates="created_annotations"
    )
    reviewer_user: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[reviewed_by]
    )
    parent: Mapped[Optional["Annotation"]] = relationship(
        "Annotation", remote_side=[id], back_populates="children"
    )
    children: Mapped[List["Annotation"]] = relationship(
        "Annotation", back_populates="parent", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Annotation {self.annotation_type} {self.id}>"
