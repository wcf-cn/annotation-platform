"""Statistics API endpoints."""

import io
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.services.statistics import StatisticsService

router = APIRouter(redirect_slashes=False)


@router.get("/overview")
async def get_overview_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get global overview statistics."""
    service = StatisticsService(db)
    stats = await service.get_overview_stats()
    return stats


@router.get("/users/{user_id}")
async def get_user_stats(
    user_id: uuid.UUID,
    days: int = Query(30, ge=1, le=365, description="Number of days to include"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get statistics for a specific user."""
    # Check permissions
    if current_user.role not in ("admin", "manager") and user_id != current_user.id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    service = StatisticsService(db)
    stats = await service.get_user_stats(user_id, days)
    return stats


@router.get("/projects/{project_id}")
async def get_project_stats(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get statistics for a specific project."""
    service = StatisticsService(db)
    stats = await service.get_project_stats(project_id)

    if not stats:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Project not found")

    return stats


@router.get("/projects/{project_id}/quality")
async def get_quality_stats(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get quality statistics for a project."""
    # Only managers and admins can view quality stats
    if current_user.role not in ("admin", "manager"):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    service = StatisticsService(db)
    stats = await service.get_quality_stats(project_id)
    return stats


@router.get("/export")
async def export_stats(
    format: str = Query("csv", pattern="^(csv|excel)$", description="Export format"),
    project_id: Optional[uuid.UUID] = Query(None, description="Filter by project"),
    user_id: Optional[uuid.UUID] = Query(None, description="Filter by user"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export statistics to CSV or Excel."""
    # Only managers and admins can export
    if current_user.role not in ("admin", "manager"):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    service = StatisticsService(db)

    # Gather data
    overview = await service.get_overview_stats()

    export_data = {
        "generated_at": datetime.utcnow().isoformat(),
        "generated_by": current_user.username,
        "overview": overview,
    }

    if project_id:
        project_stats = await service.get_project_stats(project_id)
        quality_stats = await service.get_quality_stats(project_id)
        export_data["project"] = project_stats
        export_data["quality"] = quality_stats

    if user_id:
        user_stats = await service.get_user_stats(user_id)
        export_data["user"] = user_stats

    if format == "csv":
        return _export_csv(export_data)
    else:
        return _export_excel(export_data)


def _export_csv(data: dict) -> StreamingResponse:
    """Export data as CSV."""
    import csv

    output = io.StringIO()
    writer = csv.writer(output)

    # Write overview
    writer.writerow(["Overview Statistics"])
    writer.writerow(["Metric", "Value"])
    for key, value in data.get("overview", {}).items():
        writer.writerow([key, value])

    writer.writerow([])

    # Write project stats if available
    if "project" in data:
        writer.writerow(["Project Statistics"])
        for key, value in data["project"].items():
            if not isinstance(value, list):
                writer.writerow([key, value])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=stats_export_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        },
    )


def _export_excel(data: dict) -> StreamingResponse:
    """Export data as Excel."""
    wb = Workbook()

    # Overview sheet
    ws_overview = wb.active
    ws_overview.title = "Overview"
    ws_overview.append(["Metric", "Value"])
    for key, value in data.get("overview", {}).items():
        ws_overview.append([key, value])

    # Project sheet if available
    if "project" in data:
        ws_project = wb.create_sheet("Project")
        ws_project.append(["Metric", "Value"])
        for key, value in data["project"].items():
            if not isinstance(value, list):
                ws_project.append([key, value])

    # Quality sheet if available
    if "quality" in data:
        ws_quality = wb.create_sheet("Quality")
        ws_quality.append(["Metric", "Value"])
        for key, value in data["quality"].items():
            if not isinstance(value, list):
                ws_quality.append([key, value])

        # Add label distribution
        if data["quality"].get("label_distribution"):
            ws_quality.append([])
            ws_quality.append(["Label Distribution"])
            ws_quality.append(["Label", "Count"])
            for item in data["quality"]["label_distribution"]:
                ws_quality.append([item["label"], item["count"]])

    # User sheet if available
    if "user" in data:
        ws_user = wb.create_sheet("User")
        ws_user.append(["Metric", "Value"])
        for key, value in data["user"].items():
            if not isinstance(value, list):
                ws_user.append([key, value])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=stats_export_{datetime.utcnow().strftime('%Y%m%d')}.xlsx"
        },
    )
