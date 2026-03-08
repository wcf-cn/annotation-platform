"""Statistics calculation service."""

import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy import func, select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.annotation import Annotation
from app.models.image import Image
from app.models.project import Project
from app.models.task import Task, TaskImage
from app.models.user import User


class StatisticsService:
    """Service for calculating various statistics."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_overview_stats(self) -> dict[str, Any]:
        """Get global overview statistics."""
        # Count total projects
        projects_count = await self.db.scalar(
            select(func.count(Project.id))
        )

        # Count total tasks
        tasks_count = await self.db.scalar(
            select(func.count(Task.id))
        )

        # Count completed tasks
        completed_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(Task.status == "completed")
        )

        # Count total images
        images_count = await self.db.scalar(
            select(func.count(Image.id))
        )

        # Count total annotations
        annotations_count = await self.db.scalar(
            select(func.count(Annotation.id))
        )

        # Count reviewed annotations
        reviewed_annotations = await self.db.scalar(
            select(func.count(Annotation.id)).where(Annotation.is_reviewed == True)
        )

        # Count active users
        active_users = await self.db.scalar(
            select(func.count(User.id)).where(User.status == "active")
        )

        return {
            "projects_count": projects_count or 0,
            "tasks_count": tasks_count or 0,
            "completed_tasks": completed_tasks or 0,
            "task_completion_rate": round((completed_tasks or 0) / (tasks_count or 1) * 100, 1),
            "images_count": images_count or 0,
            "annotations_count": annotations_count or 0,
            "reviewed_annotations": reviewed_annotations or 0,
            "review_rate": round((reviewed_annotations or 0) / (annotations_count or 1) * 100, 1),
            "active_users": active_users or 0,
        }

    async def get_user_stats(
        self,
        user_id: uuid.UUID,
        days: int = 30,
    ) -> dict[str, Any]:
        """Get statistics for a specific user."""
        start_date = datetime.utcnow() - timedelta(days=days)

        # Total annotations
        total_annotations = await self.db.scalar(
            select(func.count(Annotation.id)).where(
                Annotation.annotator_id == user_id
            )
        )

        # Annotations in period
        period_annotations = await self.db.scalar(
            select(func.count(Annotation.id)).where(
                and_(
                    Annotation.annotator_id == user_id,
                    Annotation.created_at >= start_date,
                )
            )
        )

        # Reviewed annotations
        reviewed = await self.db.scalar(
            select(func.count(Annotation.id)).where(
                and_(
                    Annotation.annotator_id == user_id,
                    Annotation.is_reviewed == True,
                )
            )
        )

        # Approved annotations
        approved = await self.db.scalar(
            select(func.count(Annotation.id)).where(
                and_(
                    Annotation.annotator_id == user_id,
                    Annotation.review_status == "approved",
                )
            )
        )

        # Rejected annotations
        rejected = await self.db.scalar(
            select(func.count(Annotation.id)).where(
                and_(
                    Annotation.annotator_id == user_id,
                    Annotation.review_status == "rejected",
                )
            )
        )

        # Assigned tasks
        assigned_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(Task.assignee_id == user_id)
        )

        # Completed tasks
        completed_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(
                and_(
                    Task.assignee_id == user_id,
                    Task.status == "completed",
                )
            )
        )

        # Daily trend
        daily_trend = await self._get_daily_annotation_trend(user_id, days)

        return {
            "user_id": str(user_id),
            "period_days": days,
            "total_annotations": total_annotations or 0,
            "period_annotations": period_annotations or 0,
            "reviewed_annotations": reviewed or 0,
            "approved_annotations": approved or 0,
            "rejected_annotations": rejected or 0,
            "approval_rate": round((approved or 0) / (reviewed or 1) * 100, 1),
            "assigned_tasks": assigned_tasks or 0,
            "completed_tasks": completed_tasks or 0,
            "daily_trend": daily_trend,
        }

    async def get_project_stats(
        self,
        project_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Get statistics for a specific project."""
        # Get project info
        project = await self.db.scalar(
            select(Project).where(Project.id == project_id)
        )
        if not project:
            return {}

        # Count tasks
        total_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(Task.project_id == project_id)
        )

        # Count by status
        pending_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(
                and_(Task.project_id == project_id, Task.status == "pending")
            )
        )

        in_progress_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(
                and_(Task.project_id == project_id, Task.status == "in_progress")
            )
        )

        completed_tasks = await self.db.scalar(
            select(func.count(Task.id)).where(
                and_(Task.project_id == project_id, Task.status == "completed")
            )
        )

        # Count images through tasks
        images_count = await self.db.scalar(
            select(func.count(func.distinct(TaskImage.image_id)))
            .select_from(TaskImage)
            .join(Task)
            .where(Task.project_id == project_id)
        )

        # Count annotations
        annotations_count = await self.db.scalar(
            select(func.count(Annotation.id))
            .select_from(Annotation)
            .join(Task)
            .where(Task.project_id == project_id)
        )

        # Progress by task
        task_progress = await self._get_task_progress(project_id)

        return {
            "project_id": str(project_id),
            "project_name": project.name,
            "project_status": project.status,
            "total_tasks": total_tasks or 0,
            "pending_tasks": pending_tasks or 0,
            "in_progress_tasks": in_progress_tasks or 0,
            "completed_tasks": completed_tasks or 0,
            "images_count": images_count or 0,
            "annotations_count": annotations_count or 0,
            "completion_rate": round((completed_tasks or 0) / (total_tasks or 1) * 100, 1),
            "task_progress": task_progress,
        }

    async def get_quality_stats(
        self,
        project_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Get quality statistics for a project."""
        # Count reviewed annotations
        total_reviewed = await self.db.scalar(
            select(func.count(Annotation.id))
            .select_from(Annotation)
            .join(Task)
            .where(
                and_(
                    Task.project_id == project_id,
                    Annotation.is_reviewed == True,
                )
            )
        )

        # Approved
        approved = await self.db.scalar(
            select(func.count(Annotation.id))
            .select_from(Annotation)
            .join(Task)
            .where(
                and_(
                    Task.project_id == project_id,
                    Annotation.review_status == "approved",
                )
            )
        )

        # Rejected
        rejected = await self.db.scalar(
            select(func.count(Annotation.id))
            .select_from(Annotation)
            .join(Task)
            .where(
                and_(
                    Task.project_id == project_id,
                    Annotation.review_status == "rejected",
                )
            )
        )

        # Annotation distribution by label
        label_distribution = await self._get_label_distribution(project_id)

        # Annotator performance
        annotator_performance = await self._get_annotator_performance(project_id)

        return {
            "project_id": str(project_id),
            "total_reviewed": total_reviewed or 0,
            "approved": approved or 0,
            "rejected": rejected or 0,
            "approval_rate": round((approved or 0) / (total_reviewed or 1) * 100, 1),
            "rejection_rate": round((rejected or 0) / (total_reviewed or 1) * 100, 1),
            "label_distribution": label_distribution,
            "annotator_performance": annotator_performance,
        }

    async def _get_daily_annotation_trend(
        self,
        user_id: uuid.UUID,
        days: int,
    ) -> list[dict[str, Any]]:
        """Get daily annotation count for a user."""
        start_date = datetime.utcnow() - timedelta(days=days)

        result = await self.db.execute(
            select(
                func.date(Annotation.created_at).label("date"),
                func.count(Annotation.id).label("count"),
            )
            .where(
                and_(
                    Annotation.annotator_id == user_id,
                    Annotation.created_at >= start_date,
                )
            )
            .group_by(func.date(Annotation.created_at))
            .order_by(func.date(Annotation.created_at))
        )

        return [
            {"date": str(row.date), "count": row.count}
            for row in result
        ]

    async def _get_task_progress(
        self,
        project_id: uuid.UUID,
    ) -> list[dict[str, Any]]:
        """Get progress for each task in a project."""
        result = await self.db.execute(
            select(
                Task.id,
                Task.name,
                Task.status,
                func.count(TaskImage.id).label("total_images"),
            )
            .outerjoin(TaskImage)
            .where(Task.project_id == project_id)
            .group_by(Task.id)
            .order_by(Task.created_at)
        )

        return [
            {
                "task_id": str(row.id),
                "task_name": row.name,
                "status": row.status,
                "total_images": row.total_images,
            }
            for row in result
        ]

    async def _get_label_distribution(
        self,
        project_id: uuid.UUID,
    ) -> list[dict[str, Any]]:
        """Get annotation distribution by label category."""
        from app.models.label import Label, LabelCategory

        result = await self.db.execute(
            select(
                LabelCategory.name,
                func.count(Annotation.id).label("count"),
            )
            .select_from(Annotation)
            .join(Label)
            .join(LabelCategory)
            .join(Task)
            .where(Task.project_id == project_id)
            .group_by(LabelCategory.id, LabelCategory.name)
            .order_by(func.count(Annotation.id).desc())
        )

        return [
            {"label": row.name, "count": row.count}
            for row in result
        ]

    async def _get_annotator_performance(
        self,
        project_id: uuid.UUID,
    ) -> list[dict[str, Any]]:
        """Get performance metrics for each annotator in a project."""
        result = await self.db.execute(
            select(
                User.id,
                User.username,
                func.count(Annotation.id).label("total_annotations"),
                func.sum(
                    func.case((Annotation.review_status == "approved", 1), else_=0)
                ).label("approved"),
                func.sum(
                    func.case((Annotation.review_status == "rejected", 1), else_=0)
                ).label("rejected"),
            )
            .select_from(Annotation)
            .join(User, Annotation.annotator_id == User.id)
            .join(Task)
            .where(Task.project_id == project_id)
            .group_by(User.id, User.username)
            .order_by(func.count(Annotation.id).desc())
        )

        return [
            {
                "user_id": str(row.id),
                "username": row.username,
                "total_annotations": row.total_annotations,
                "approved": row.approved or 0,
                "rejected": row.rejected or 0,
                "approval_rate": round(
                    (row.approved or 0) / max(row.total_annotations, 1) * 100, 1
                ),
            }
            for row in result
        ]
