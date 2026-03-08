"""Notification service for sending real-time updates."""

import uuid
from typing import Any, Optional

from app.core.websocket import manager
from app.core.logging import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Service for sending real-time notifications via WebSocket."""

    # Event types
    EVENT_ANNOTATION_CREATED = "annotation:created"
    EVENT_ANNOTATION_UPDATED = "annotation:updated"
    EVENT_ANNOTATION_DELETED = "annotation:deleted"
    EVENT_ANNOTATION_REVIEWED = "annotation:reviewed"

    EVENT_TASK_ASSIGNED = "task:assigned"
    EVENT_TASK_COMPLETED = "task:completed"
    EVENT_TASK_STATUS_CHANGED = "task:status_changed"

    EVENT_MODEL_INFERENCE_DONE = "model:inference_done"
    EVENT_STATS_UPDATED = "stats:updated"

    @staticmethod
    async def notify_annotation_created(
        project_id: str,
        annotation_id: str,
        annotator_id: str,
        annotation_data: dict[str, Any],
    ) -> None:
        """Notify project members about new annotation."""
        await manager.send_to_project(
            project_id=project_id,
            event=NotificationService.EVENT_ANNOTATION_CREATED,
            data={
                "annotation_id": annotation_id,
                "annotator_id": annotator_id,
                "annotation": annotation_data,
            }
        )

    @staticmethod
    async def notify_annotation_updated(
        project_id: str,
        annotation_id: str,
        annotation_data: dict[str, Any],
    ) -> None:
        """Notify project members about annotation update."""
        await manager.send_to_project(
            project_id=project_id,
            event=NotificationService.EVENT_ANNOTATION_UPDATED,
            data={
                "annotation_id": annotation_id,
                "annotation": annotation_data,
            }
        )

    @staticmethod
    async def notify_annotation_deleted(
        project_id: str,
        annotation_id: str,
    ) -> None:
        """Notify project members about annotation deletion."""
        await manager.send_to_project(
            project_id=project_id,
            event=NotificationService.EVENT_ANNOTATION_DELETED,
            data={
                "annotation_id": annotation_id,
            }
        )

    @staticmethod
    async def notify_annotation_reviewed(
        user_id: str,
        annotation_id: str,
        review_status: str,
        reviewer_comment: Optional[str] = None,
    ) -> None:
        """Notify annotator about review result."""
        await manager.send_to_user(
            user_id=user_id,
            event=NotificationService.EVENT_ANNOTATION_REVIEWED,
            data={
                "annotation_id": annotation_id,
                "review_status": review_status,
                "reviewer_comment": reviewer_comment,
            }
        )

    @staticmethod
    async def notify_task_assigned(
        user_id: str,
        task_id: str,
        task_name: str,
        project_id: str,
    ) -> None:
        """Notify user about task assignment."""
        await manager.send_to_user(
            user_id=user_id,
            event=NotificationService.EVENT_TASK_ASSIGNED,
            data={
                "task_id": task_id,
                "task_name": task_name,
                "project_id": project_id,
            }
        )

    @staticmethod
    async def notify_task_completed(
        project_id: str,
        task_id: str,
        task_name: str,
        assignee_id: str,
    ) -> None:
        """Notify project managers about task completion."""
        await manager.send_to_project(
            project_id=project_id,
            event=NotificationService.EVENT_TASK_COMPLETED,
            data={
                "task_id": task_id,
                "task_name": task_name,
                "assignee_id": assignee_id,
            }
        )

    @staticmethod
    async def notify_task_status_changed(
        user_id: str,
        task_id: str,
        old_status: str,
        new_status: str,
    ) -> None:
        """Notify user about task status change."""
        await manager.send_to_user(
            user_id=user_id,
            event=NotificationService.EVENT_TASK_STATUS_CHANGED,
            data={
                "task_id": task_id,
                "old_status": old_status,
                "new_status": new_status,
            }
        )

    @staticmethod
    async def notify_model_inference_done(
        user_id: str,
        inference_id: str,
        result: dict[str, Any],
    ) -> None:
        """Notify user about model inference completion."""
        await manager.send_to_user(
            user_id=user_id,
            event=NotificationService.EVENT_MODEL_INFERENCE_DONE,
            data={
                "inference_id": inference_id,
                "result": result,
            }
        )

    @staticmethod
    async def notify_stats_updated(
        project_id: str,
        stats_type: str,
        stats_data: dict[str, Any],
    ) -> None:
        """Notify project members about statistics update."""
        await manager.send_to_project(
            project_id=project_id,
            event=NotificationService.EVENT_STATS_UPDATED,
            data={
                "stats_type": stats_type,
                "stats": stats_data,
            }
        )


# Convenience instance
notification = NotificationService()
