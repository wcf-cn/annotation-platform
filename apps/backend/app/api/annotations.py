import uuid
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import get_current_user
from app.core.database import get_db
from app.models.annotation import Annotation
from app.models.image import Image
from app.models.user import User
from app.schemas.task import AnnotationCreate, AnnotationUpdate, AnnotationResponse

router = APIRouter(redirect_slashes=False)


@router.get("", response_model=List[AnnotationResponse])
async def list_annotations(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    image_id: Optional[uuid.UUID] = None,
    task_id: Optional[uuid.UUID] = None,
    annotation_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[Annotation]:
    query = select(Annotation)

    if image_id:
        query = query.where(Annotation.image_id == image_id)
    if task_id:
        query = query.where(Annotation.task_id == task_id)
    if annotation_type:
        query = query.where(Annotation.annotation_type == annotation_type)

    query = query.order_by(Annotation.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=AnnotationResponse, status_code=status.HTTP_201_CREATED)
async def create_annotation(
    annotation_in: AnnotationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Annotation:
    # Verify image exists
    result = await db.execute(select(Image).where(Image.id == annotation_in.image_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Image not found")

    # Validate annotation type
    valid_types = ["bbox", "polygon", "keypoint", "classification"]
    if annotation_in.annotation_type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid annotation type. Must be one of: {valid_types}"
        )

    annotation = Annotation(
        image_id=annotation_in.image_id,
        task_id=annotation_in.task_id,
        label_id=annotation_in.label_id,
        annotator_id=current_user.id,
        annotation_type=annotation_in.annotation_type,
        data=annotation_in.data,
        attributes=annotation_in.attributes,
        confidence=annotation_in.confidence,
        parent_id=annotation_in.parent_id,
    )
    db.add(annotation)
    await db.commit()
    await db.refresh(annotation)
    return annotation


@router.post("/batch", response_model=List[AnnotationResponse], status_code=status.HTTP_201_CREATED)
async def create_annotations_batch(
    annotations_in: List[AnnotationCreate],
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> List[Annotation]:
    """Create multiple annotations at once (useful for pre-annotations)"""
    annotations = []
    valid_types = ["bbox", "polygon", "keypoint", "classification"]

    for annotation_in in annotations_in:
        if annotation_in.annotation_type not in valid_types:
            continue

        annotation = Annotation(
            image_id=annotation_in.image_id,
            task_id=annotation_in.task_id,
            label_id=annotation_in.label_id,
            annotator_id=current_user.id,
            annotation_type=annotation_in.annotation_type,
            data=annotation_in.data,
            attributes=annotation_in.attributes,
            confidence=annotation_in.confidence,
            parent_id=annotation_in.parent_id,
        )
        db.add(annotation)
        annotations.append(annotation)

    await db.commit()
    for annotation in annotations:
        await db.refresh(annotation)
    return annotations


@router.get("/{annotation_id}", response_model=AnnotationResponse)
async def get_annotation(
    annotation_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Annotation:
    result = await db.execute(select(Annotation).where(Annotation.id == annotation_id))
    annotation = result.scalar_one_or_none()
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return annotation


@router.put("/{annotation_id}", response_model=AnnotationResponse)
async def update_annotation(
    annotation_id: uuid.UUID,
    annotation_in: AnnotationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Annotation:
    result = await db.execute(select(Annotation).where(Annotation.id == annotation_id))
    annotation = result.scalar_one_or_none()
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")

    # Check if user can edit (annotator, manager, or admin)
    is_owner = annotation.annotator_id == current_user.id
    is_manager = current_user.role in ["admin", "manager"]

    if not (is_owner or is_manager):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    update_data = annotation_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(annotation, field, value)

    await db.commit()
    await db.refresh(annotation)
    return annotation


@router.delete("/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_annotation(
    annotation_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(select(Annotation).where(Annotation.id == annotation_id))
    annotation = result.scalar_one_or_none()
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")

    is_owner = annotation.annotator_id == current_user.id
    is_manager = current_user.role in ["admin", "manager"]

    if not (is_owner or is_manager):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    await db.delete(annotation)
    await db.commit()


@router.post("/{annotation_id}/review", response_model=AnnotationResponse)
async def review_annotation(
    annotation_id: uuid.UUID,
    status: str,  # approved or rejected
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Annotation:
    """Review an annotation (approve or reject)"""
    if current_user.role not in ["admin", "manager", "reviewer"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    result = await db.execute(select(Annotation).where(Annotation.id == annotation_id))
    annotation = result.scalar_one_or_none()
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")

    if status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Status must be 'approved' or 'rejected'")

    from datetime import datetime
    annotation.is_reviewed = True
    annotation.reviewed_by = current_user.id
    annotation.reviewed_at = datetime.utcnow()
    annotation.review_status = status

    await db.commit()
    await db.refresh(annotation)
    return annotation
