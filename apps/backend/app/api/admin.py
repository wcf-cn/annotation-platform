import uuid
from datetime import datetime
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.database import get_db
from app.core.security import get_password_hash
from app.models.registration_request import RegistrationRequest
from app.models.user import User
from app.schemas.registration_request import (
    ApprovalRequest,
    RegistrationRequestList,
    RejectionRequest,
)

router = APIRouter(redirect_slashes=False)


@router.get("", response_model=List[RegistrationRequestList])
async def list_registration_requests(
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status_filter: str = "pending",
) -> List[RegistrationRequest]:
    """List all registration requests. Admin only."""
    result = await db.execute(
        select(RegistrationRequest)
        .where(RegistrationRequest.status == status_filter)
        .order_by(RegistrationRequest.created_at.desc())
    )
    return result.scalars().all()


@router.post("/{request_id}/approve")
async def approve_registration_request(
    request_id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    approval: ApprovalRequest = ApprovalRequest(),
) -> dict:
    """Approve a registration request. Admin only."""
    result = await db.execute(
        select(RegistrationRequest).where(RegistrationRequest.id == request_id)
    )
    registration_request = result.scalar_one_or_none()

    if not registration_request:
        raise HTTPException(status_code=404, detail="Registration request not found")

    if registration_request.status != "pending":
        raise HTTPException(status_code=400, detail="Registration request already processed")

    # Create the user
    user = User(
        username=registration_request.username,
        email=registration_request.email,
        password_hash=registration_request.password_hash,
        role="annotator",
        status="active",
    )
    db.add(user)

    # Update the registration request
    registration_request.status = "approved"
    registration_request.reviewed_by = admin.id
    registration_request.reviewed_at = datetime.utcnow()
    registration_request.admin_note = approval.admin_note
    registration_request.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)

    return {"message": "Registration request approved", "user_id": str(user.id)}


@router.post("/{request_id}/reject")
async def reject_registration_request(
    request_id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    rejection: RejectionRequest = RejectionRequest(),
) -> dict:
    """Reject a registration request. Admin only."""
    result = await db.execute(
        select(RegistrationRequest).where(RegistrationRequest.id == request_id)
    )
    registration_request = result.scalar_one_or_none()

    if not registration_request:
        raise HTTPException(status_code=404, detail="Registration request not found")

    if registration_request.status != "pending":
        raise HTTPException(status_code=400, detail="Registration request already processed")

    # Update the registration request
    registration_request.status = "rejected"
    registration_request.reviewed_by = admin.id
    registration_request.reviewed_at = datetime.utcnow()
    registration_request.admin_note = rejection.admin_note
    registration_request.updated_at = datetime.utcnow()

    await db.commit()

    return {"message": "Registration request rejected"}
