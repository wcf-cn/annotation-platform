import uuid
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin_or_manager
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter(redirect_slashes=False)


@router.get("", response_model=List[UserResponse])
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_admin_or_manager)],
    role: Optional[str] = Query(None, description="Filter by role (annotator, reviewer, manager)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
) -> List[User]:
    """List all users. Admin or manager only.

    Supports filtering by role and status.
    """
    query = select(User).order_by(User.created_at.desc())

    if role is not None:
        query = query.where(User.role == role)

    if status is not None:
        query = query.where(User.status == status)

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
