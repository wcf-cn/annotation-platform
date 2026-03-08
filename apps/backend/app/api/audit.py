"""Audit log API endpoints."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.audit_log import AuditAction, ResourceType
from app.models.user import User
from app.services.audit import AuditService

router = APIRouter(redirect_slashes=False)


@router.get("/logs")
async def list_audit_logs(
    request: Request,
    action: Optional[str] = Query(None, description="Filter by action type"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    user_id: Optional[uuid.UUID] = Query(None, description="Filter by user ID"),
    limit: int = Query(100, ge=1, le=1000, description="Number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List audit logs with optional filtering.

    Requires admin or manager role.
    """
    # Check permissions
    if current_user.role not in ("admin", "manager"):
        # Non-admin users can only see their own logs
        user_id = current_user.id

    service = AuditService(db)
    logs = await service.get_logs(
        action=action,
        resource_type=resource_type,
        user_id=user_id,
        limit=limit,
        offset=offset,
    )
    total = await service.count_logs(
        action=action,
        resource_type=resource_type,
        user_id=user_id,
    )

    return {
        "items": [log.to_dict() for log in logs],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/logs/{log_id}")
async def get_audit_log(
    log_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific audit log entry."""
    from sqlalchemy import select

    from app.models.audit_log import AuditLog

    result = await db.execute(
        select(AuditLog).where(AuditLog.id == log_id)
    )
    log = result.scalar_one_or_none()

    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Audit log not found")

    # Check permissions
    if current_user.role not in ("admin", "manager") and log.user_id != current_user.id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    return log.to_dict()


@router.get("/users/{user_id}/logs")
async def get_user_audit_logs(
    user_id: uuid.UUID,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit logs for a specific user."""
    # Check permissions
    if current_user.role not in ("admin", "manager") and user_id != current_user.id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    service = AuditService(db)
    logs = await service.get_user_logs(
        user_id=user_id,
        limit=limit,
        offset=offset,
    )

    return {
        "items": [log.to_dict() for log in logs],
        "user_id": str(user_id),
        "limit": limit,
        "offset": offset,
    }


@router.get("/resources/{resource_type}/{resource_id}/logs")
async def get_resource_audit_logs(
    resource_type: str,
    resource_id: uuid.UUID,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit logs for a specific resource."""
    service = AuditService(db)
    logs = await service.get_resource_logs(
        resource_type=resource_type,
        resource_id=resource_id,
        limit=limit,
    )

    return {
        "items": [log.to_dict() for log in logs],
        "resource_type": resource_type,
        "resource_id": str(resource_id),
    }


@router.get("/actions")
async def list_actions():
    """List all available action types."""
    return {
        "actions": [
            {"value": AuditAction.LOGIN, "label": "Login"},
            {"value": AuditAction.LOGOUT, "label": "Logout"},
            {"value": AuditAction.LOGIN_FAILED, "label": "Login Failed"},
            {"value": AuditAction.CREATE, "label": "Create"},
            {"value": AuditAction.UPDATE, "label": "Update"},
            {"value": AuditAction.DELETE, "label": "Delete"},
            {"value": AuditAction.EXPORT, "label": "Export"},
            {"value": AuditAction.ANNOTATION_CREATE, "label": "Annotation Create"},
            {"value": AuditAction.ANNOTATION_UPDATE, "label": "Annotation Update"},
            {"value": AuditAction.ANNOTATION_DELETE, "label": "Annotation Delete"},
            {"value": AuditAction.ANNOTATION_REVIEW, "label": "Annotation Review"},
            {"value": AuditAction.TASK_ASSIGN, "label": "Task Assign"},
            {"value": AuditAction.TASK_STATUS_CHANGE, "label": "Task Status Change"},
            {"value": AuditAction.MODEL_INFERENCE, "label": "Model Inference"},
        ]
    }


@router.get("/resource-types")
async def list_resource_types():
    """List all available resource types."""
    return {
        "resource_types": [
            {"value": ResourceType.USER, "label": "User"},
            {"value": ResourceType.PROJECT, "label": "Project"},
            {"value": ResourceType.TASK, "label": "Task"},
            {"value": ResourceType.IMAGE, "label": "Image"},
            {"value": ResourceType.ANNOTATION, "label": "Annotation"},
            {"value": ResourceType.LABEL, "label": "Label"},
            {"value": ResourceType.TEAM, "label": "Team"},
            {"value": ResourceType.EXPORT, "label": "Export"},
        ]
    }
