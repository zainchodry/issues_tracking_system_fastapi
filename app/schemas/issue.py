from datetime import datetime
from typing import Optional

from pydantic import Field

from app.models.enum import IssuePriority, IssueStatus
from app.schemas.common import BaseSchema


class IssueCreate(BaseSchema):
    title: str = Field(..., min_length=3, max_length=200)

    description: Optional[str] = None

    priority: IssuePriority = IssuePriority.MEDIUM

    assignee_id: Optional[int] = None

    project_id: int


class IssueUpdate(BaseSchema):
    title: Optional[str] = Field(None, min_length=3, max_length=200)

    description: Optional[str] = None

    priority: Optional[IssuePriority] = None

    status: Optional[IssueStatus] = None

    assignee_id: Optional[int] = None


class IssueResponse(BaseSchema):
    id: int

    title: str

    description: Optional[str]

    priority: IssuePriority

    status: IssueStatus

    project_id: int

    assignee_id: Optional[int]

    created_at: datetime

    updated_at: datetime