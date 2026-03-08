import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.team import Team
    from app.models.project import Project
    from app.models.task import Task
    from app.models.image import Image
    from app.models.annotation import Annotation


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="annotator")
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    team: Mapped[Optional["Team"]] = relationship(
        "Team", foreign_keys=[team_id], back_populates="members"
    )
    led_teams: Mapped[List["Team"]] = relationship(
        "Team", foreign_keys="Team.leader_id", back_populates="leader"
    )
    projects: Mapped[List["Project"]] = relationship(
        "Project", back_populates="creator"
    )
    assigned_tasks: Mapped[List["Task"]] = relationship(
        "Task", foreign_keys="Task.assignee_id", back_populates="assignee"
    )
    reviewing_tasks: Mapped[List["Task"]] = relationship(
        "Task", foreign_keys="Task.reviewer_id", back_populates="reviewer"
    )
    uploaded_images: Mapped[List["Image"]] = relationship(
        "Image", back_populates="uploader"
    )
    created_annotations: Mapped[List["Annotation"]] = relationship(
        "Annotation", foreign_keys="Annotation.annotator_id", back_populates="annotator"
    )

    def __repr__(self) -> str:
        return f"<User {self.username}>"
