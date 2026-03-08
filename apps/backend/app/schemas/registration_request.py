import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class RegistrationRequestCreate(BaseModel):
    """Schema for creating a registration request."""
    username: str
    email: EmailStr
    password: str
    reason: Optional[str] = None


class RegistrationRequestResponse(BaseModel):
    """Schema for registration request response."""
    id: uuid.UUID
    username: str
    email: str
    status: str
    reason: Optional[str] = None
    admin_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RegistrationRequestList(BaseModel):
    """Schema for registration request list item."""
    id: uuid.UUID
    username: str
    email: str
    status: str
    reason: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ApprovalRequest(BaseModel):
    """Schema for approval request."""
    admin_note: Optional[str] = None


class RejectionRequest(BaseModel):
    """Schema for rejection request."""
    admin_note: Optional[str] = None


class RegistrationRequestStatusResponse(BaseModel):
    """Schema for checking registration request status."""
    id: uuid.UUID
    username: str
    email: str
    status: str
    admin_note: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None
