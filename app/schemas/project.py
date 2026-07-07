from datetime import datetime
from typing import Optional

from pydantic import Field

from app.schemas.common import BaseSchema


class ProjectCreate(BaseSchema):
    title: str = Field(..., min_length=3, max_length=150)
    description: Optional[str] = None


class ProjectUpdate(BaseSchema):
    title: Optional[str] = Field(None, min_length=3, max_length=150)
    description: Optional[str] = None


class ProjectResponse(BaseSchema):
    id: int
    title: str
    description: Optional[str]

    owner_id: int

    created_at: datetime
    updated_at: datetime