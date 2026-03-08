import uuid
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import get_current_user
from app.core.database import get_db
from app.models.annotation import Annotation
from app.models.image import Image
from app.models.label import Label, LabelCategory
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.project import (
    LabelCategoryCreate,
    LabelCategoryResponse,
    ProjectCreate,
    ProjectDetailResponse,
    ProjectResponse,
    ProjectStats,
    ProjectUpdate,
)

router = APIRouter(redirect_slashes=False)


@router.get("", response_model=List[ProjectResponse])
async def list_projects(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: int = 0,
    limit: int = 20,
) -> List[Project]:
    result = await db.execute(
        select(Project)
        .order_by(Project.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_in: ProjectCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    project = Project(
        **project_in.model_dump(),
        creator_id=current_user.id,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.label_categories))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get statistics
    # Task count
    task_count_result = await db.execute(
        select(func.count(Task.id)).where(Task.project_id == project_id)
    )
    task_count = task_count_result.scalar() or 0

    # Image count
    image_count_result = await db.execute(
        select(func.count(Image.id)).where(Image.project_id == project_id)
    )
    image_count = image_count_result.scalar() or 0

    # Annotation count (via tasks in this project)
    annotation_count_result = await db.execute(
        select(func.count(Annotation.id))
        .join(Task, Annotation.task_id == Task.id)
        .where(Task.project_id == project_id)
    )
    annotation_count = annotation_count_result.scalar() or 0

    # Pending review count
    pending_review_result = await db.execute(
        select(func.count(Annotation.id))
        .join(Task, Annotation.task_id == Task.id)
        .where(Task.project_id == project_id)
        .where(Annotation.is_reviewed == False)
    )
    pending_review_count = pending_review_result.scalar() or 0

    # Create stats object and attach to response
    project.stats = ProjectStats(
        task_count=task_count,
        image_count=image_count,
        annotation_count=annotation_count,
        pending_review_count=pending_review_count,
    )

    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    project_in: ProjectUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    update_data = project_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    await db.delete(project)
    await db.commit()


@router.post(
    "/{project_id}/labels",
    response_model=LabelCategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_label_category(
    project_id: uuid.UUID,
    category_in: LabelCategoryCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> LabelCategory:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    category = LabelCategory(
        project_id=project_id,
        name=category_in.name,
        type=category_in.type,
        color=category_in.color,
    )
    db.add(category)
    await db.flush()

    for label_data in category_in.labels:
        label = Label(
            category_id=category.id,
            name=label_data.name,
            color=label_data.color,
            attributes=label_data.attributes,
        )
        db.add(label)

    await db.commit()
    await db.refresh(category)
    return category
