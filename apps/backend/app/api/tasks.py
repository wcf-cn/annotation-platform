import uuid
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import get_current_user
from app.core.database import get_db
from app.models.task import Task, TaskImage
from app.models.image import Image
from app.models.user import User
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskDetailResponse,
    TaskImageResponse,
)

router = APIRouter(redirect_slashes=False)


@router.get("", response_model=List[TaskResponse])
async def list_tasks(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: Optional[uuid.UUID] = None,
    assignee_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> List[Task]:
    query = select(Task)

    if project_id:
        query = query.where(Task.project_id == project_id)
    if assignee_id:
        query = query.where(Task.assignee_id == assignee_id)
    if status:
        query = query.where(Task.status == status)

    query = query.order_by(Task.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    task = Task(
        name=task_in.name,
        description=task_in.description,
        project_id=task_in.project_id,
        assignee_id=task_in.assignee_id,
        reviewer_id=task_in.reviewer_id,
        priority=task_in.priority,
        due_date=task_in.due_date,
        metadata=task_in.metadata,
    )
    db.add(task)
    await db.flush()

    # Add images to task
    for idx, image_id in enumerate(task_in.image_ids):
        task_image = TaskImage(
            task_id=task.id,
            image_id=image_id,
            order=idx,
        )
        db.add(task_image)

    await db.commit()
    await db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskDetailResponse)
async def get_task(
    task_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.task_images).selectinload(TaskImage.image))
        .where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: uuid.UUID,
    task_in: TaskUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Check permissions
    is_manager = current_user.role in ["admin", "manager"]
    is_assignee = task.assignee_id == current_user.id
    is_reviewer = task.reviewer_id == current_user.id

    if not (is_manager or is_assignee or is_reviewer):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    update_data = task_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    await db.delete(task)
    await db.commit()


@router.post("/{task_id}/images", response_model=TaskImageResponse, status_code=status.HTTP_201_CREATED)
async def add_image_to_task(
    task_id: uuid.UUID,
    image_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TaskImage:
    # Check task exists
    result = await db.execute(select(Task).where(Task.id == task_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Task not found")

    # Check image exists
    result = await db.execute(select(Image).where(Image.id == image_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Image not found")

    # Check if already added
    result = await db.execute(
        select(TaskImage).where(TaskImage.task_id == task_id, TaskImage.image_id == image_id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Image already in task")

    # Get max order
    result = await db.execute(
        select(func.max(TaskImage.order)).where(TaskImage.task_id == task_id)
    )
    max_order = result.scalar() or -1

    task_image = TaskImage(
        task_id=task_id,
        image_id=image_id,
        order=max_order + 1,
    )
    db.add(task_image)
    await db.commit()
    await db.refresh(task_image)
    return task_image


@router.delete("/{task_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_image_from_task(
    task_id: uuid.UUID,
    image_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(
        select(TaskImage).where(TaskImage.task_id == task_id, TaskImage.image_id == image_id)
    )
    task_image = result.scalar_one_or_none()
    if not task_image:
        raise HTTPException(status_code=404, detail="Task image not found")

    await db.delete(task_image)
    await db.commit()
