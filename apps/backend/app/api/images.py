import uuid
from typing import Annotated, List, Optional
from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.image import Image
from app.models.user import User
from app.schemas.task import ImageResponse, ImageDetailResponse

router = APIRouter()

# Storage service (to be implemented with MinIO)
# For now, use local filesystem
import os
import hashlib
from PIL import Image as PILImage


async def save_image(file: UploadFile, user_id: uuid.UUID) -> Image:
    """Save uploaded image and create Image record"""
    # Read file content
    content = await file.read()

    # Calculate checksum
    checksum = hashlib.sha256(content).hexdigest()

    # Get image dimensions
    img = PILImage.open(BytesIO(content))
    width, height = img.size

    # Determine format
    fmt = img.format.lower() if img.format else "jpg"

    # Generate filename
    filename = f"{checksum[:16]}.{fmt}"

    # Create upload directory if not exists
    upload_dir = os.path.join(settings.UPLOAD_DIR, "images")
    os.makedirs(upload_dir, exist_ok=True)

    # Save file
    file_path = os.path.join(upload_dir, filename)
    with open(file_path, "wb") as f:
        f.write(content)

    # Create Image record
    image = Image(
        filename=filename,
        original_filename=file.filename or "unknown",
        file_path=file_path,
        file_size=len(content),
        width=width,
        height=height,
        format=fmt,
        checksum=checksum,
        uploaded_by=user_id,
    )

    return image


@router.post("/", response_model=ImageResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(...),
) -> Image:
    """Upload a single image"""
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    image = await save_image(file, current_user.id)
    db.add(image)
    await db.commit()
    await db.refresh(image)
    return image


@router.post("/batch", response_model=List[ImageResponse], status_code=status.HTTP_201_CREATED)
async def upload_images_batch(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    files: List[UploadFile] = File(...),
) -> List[Image]:
    """Upload multiple images"""
    images = []
    for file in files:
        if not file.content_type or not file.content_type.startswith("image/"):
            continue
        image = await save_image(file, current_user.id)
        db.add(image)
        images.append(image)

    await db.commit()
    for image in images:
        await db.refresh(image)
    return images


@router.get("/", response_model=List[ImageResponse])
async def list_images(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: int = 0,
    limit: int = 20,
) -> List[Image]:
    result = await db.execute(
        select(Image)
        .order_by(Image.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/{image_id}", response_model=ImageDetailResponse)
async def get_image(
    image_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Image:
    result = await db.execute(select(Image).where(Image.id == image_id))
    image = result.scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    return image


@router.get("/{image_id}/file")
async def get_image_file(
    image_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Response:
    result = await db.execute(select(Image).where(Image.id == image_id))
    image = result.scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    if not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="Image file not found")

    with open(image.file_path, "rb") as f:
        content = f.read()

    media_type = f"image/{image.format}"
    return Response(content=content, media_type=media_type)


@router.delete("/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(
    image_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(select(Image).where(Image.id == image_id))
    image = result.scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    # Delete file
    if os.path.exists(image.file_path):
        os.remove(image.file_path)

    await db.delete(image)
    await db.commit()
