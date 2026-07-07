from datetime import datetime
from typing import Optional

from pydantic import Field

from app.schemas.common import BaseSchema


class CommentCreate(BaseSchema):
    content: str = Field(..., min_length=1)


class CommentUpdate(BaseSchema):
    content: Optional[str] = None


class CommentResponse(BaseSchema):
    id: int

    content: str

    issue_id: int

    author_id: int

    created_at: datetime

    updated_at: datetime