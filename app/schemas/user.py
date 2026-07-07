from datetime import datetime
from typing import Optional

from pydantic import EmailStr, Field

from app.models.enum import UserRole
from app.schemas.common import BaseSchema
from app.schemas.profile import ProfileResponse


class UserCreate(BaseSchema):
    username: str = Field(..., min_length=3, max_length=50)

    email: EmailStr

    password: str = Field(
        ...,
        min_length=8,
        max_length=100
    )

    role: UserRole = UserRole.DEVELOPER

    first_name: str
    last_name: str


class UserUpdate(BaseSchema):
    username: Optional[str] = None

    email: Optional[EmailStr] = None

    role: Optional[UserRole] = None

    is_active: Optional[bool] = None


class UserResponse(BaseSchema):
    id: int

    username: str

    email: EmailStr

    role: UserRole

    is_active: bool

    created_at: datetime

    updated_at: datetime

    profile: Optional[ProfileResponse]


class UserListResponse(BaseSchema):
    id: int

    username: str

    email: EmailStr

    role: UserRole

    is_active: bool