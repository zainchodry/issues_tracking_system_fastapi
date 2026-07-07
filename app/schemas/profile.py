from datetime import date, datetime
from typing import Optional

from pydantic import Field

from app.schemas.common import BaseSchema


class ProfileCreate(BaseSchema):
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)

    phone: Optional[str] = None
    avatar: Optional[str] = None
    bio: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    date_of_birth: Optional[date] = None


class ProfileUpdate(BaseSchema):
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)

    phone: Optional[str] = None
    avatar: Optional[str] = None
    bio: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    date_of_birth: Optional[date] = None


class ProfileResponse(BaseSchema):
    id: int
    first_name: str
    last_name: str

    phone: Optional[str]
    avatar: Optional[str]
    bio: Optional[str]
    address: Optional[str]
    city: Optional[str]
    country: Optional[str]
    date_of_birth: Optional[date]

    created_at: datetime
    updated_at: datetime
