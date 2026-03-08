import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.export import ExportService

router = APIRouter(redirect_slashes=False)


@router.get("/{project_id}/coco")
async def export_coco(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """Export project annotations in COCO format."""
    service = ExportService(db)
    try:
        data = await service.export_coco(str(project_id))
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{project_id}/yolo")
async def export_yolo(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """Export project annotations in YOLO format."""
    service = ExportService(db)
    try:
        data = await service.export_yolo(str(project_id))
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{project_id}/voc")
async def export_voc(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """Export project annotations in Pascal VOC format."""
    service = ExportService(db)
    try:
        data = await service.export_voc(str(project_id))
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
