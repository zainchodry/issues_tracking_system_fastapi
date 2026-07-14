"""
Issue Routes
------------
GET    /api/v1/issues/              - List issues (filtered by project / assignee / status)
POST   /api/v1/issues/              - Create an issue (Admin / Manager)
GET    /api/v1/issues/{issue_id}    - Get issue detail
PUT    /api/v1/issues/{issue_id}    - Update issue (Admin / Manager / assignee)
DELETE /api/v1/issues/{issue_id}    - Delete issue (Admin / Manager / project owner)
PATCH  /api/v1/issues/{issue_id}/assign      - Assign issue to a user (Admin / Manager)
PATCH  /api/v1/issues/{issue_id}/status      - Update issue status (Admin / Manager / assignee)
GET    /api/v1/issues/{issue_id}/comments    - List comments on an issue
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, get_current_manager
from app.database import get_db
from app.models.comment import Comment
from app.models.enum import IssueStatus, UserRole
from app.models.issue import Issue
from app.models.project import Project
from app.models.user import User
from app.schemas.comment import CommentResponse
from app.schemas.issue import IssueCreate, IssueResponse, IssueUpdate
from app.utils.pagination import paginate

router = APIRouter(prefix="/issues", tags=["Issues"])


def _get_issue_or_404(issue_id: int, db: Session) -> Issue:
    issue = db.get(Issue, issue_id)
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found.",
        )
    return issue


def _can_modify_issue(issue: Issue, user: User) -> bool:
    """Admin, Manager, or the assigned developer can modify."""
    return (
        user.role in (UserRole.ADMIN, UserRole.MANAGER)
        or issue.assignee_id == user.id
    )


# ─────────────────────────────────────────────────────────────────────────────
# LIST ISSUES
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/", summary="List issues with optional filters")
def list_issues(
    project_id: Optional[int] = Query(None, description="Filter by project"),
    assignee_id: Optional[int] = Query(None, description="Filter by assignee"),
    status_filter: Optional[IssueStatus] = Query(None, alias="status", description="Filter by status"),
    priority_filter: Optional[str] = Query(None, alias="priority", description="Filter by priority"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    List issues.

    - **Admin / Manager**: see all issues (optionally filtered).
    - **Developer**: sees only issues assigned to them.
    """
    query = db.query(Issue).order_by(Issue.id)

    if current_user.role == UserRole.DEVELOPER:
        query = query.filter(Issue.assignee_id == current_user.id)

    if project_id:
        query = query.filter(Issue.project_id == project_id)
    if assignee_id:
        query = query.filter(Issue.assignee_id == assignee_id)
    if status_filter:
        query = query.filter(Issue.status == status_filter)
    if priority_filter:
        query = query.filter(Issue.priority == priority_filter)

    return paginate(query, page, page_size)


# ─────────────────────────────────────────────────────────────────────────────
# CREATE ISSUE  (Admin / Manager)
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an issue [Admin/Manager]",
)
def create_issue(
    payload: IssueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_manager),
):
    """
    Create a new issue inside a project. **Admin / Manager only.**

    - **project_id**: Must be a valid existing project.
    - **assignee_id**: Optional — must be a valid user if provided.
    """
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {payload.project_id} not found.",
        )

    if payload.assignee_id:
        assignee = db.get(User, payload.assignee_id)
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Assignee user {payload.assignee_id} not found.",
            )

    issue = Issue(
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        project_id=payload.project_id,
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return issue


# ─────────────────────────────────────────────────────────────────────────────
# GET ISSUE
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{issue_id}",
    response_model=IssueResponse,
    summary="Get an issue by ID",
)
def get_issue(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve details of a single issue."""
    issue = _get_issue_or_404(issue_id, db)

    # Developers can only view issues assigned to them
    if (
        current_user.role == UserRole.DEVELOPER
        and issue.assignee_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view issues assigned to you.",
        )

    return issue


# ─────────────────────────────────────────────────────────────────────────────
# UPDATE ISSUE
# ─────────────────────────────────────────────────────────────────────────────

@router.put(
    "/{issue_id}",
    response_model=IssueResponse,
    summary="Update an issue (Admin/Manager/Assignee)",
)
def update_issue(
    issue_id: int,
    payload: IssueUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update issue fields.

    - **Admin / Manager**: can update any field including `assignee_id`.
    - **Assignee (Developer)**: can update `status` and `description` only.
    """
    issue = _get_issue_or_404(issue_id, db)

    if not _can_modify_issue(issue, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this issue.",
        )

    update_data = payload.model_dump(exclude_unset=True)

    # Developers can only change status / description
    if current_user.role == UserRole.DEVELOPER:
        allowed = {"status", "description"}
        restricted = set(update_data.keys()) - allowed
        if restricted:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Developers cannot update fields: {', '.join(restricted)}",
            )

    if "assignee_id" in update_data and update_data["assignee_id"]:
        assignee = db.get(User, update_data["assignee_id"])
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Assignee user {update_data['assignee_id']} not found.",
            )

    for field, value in update_data.items():
        setattr(issue, field, value)

    db.commit()
    db.refresh(issue)
    return issue


# ─────────────────────────────────────────────────────────────────────────────
# DELETE ISSUE  (Admin / Manager / Project Owner)
# ─────────────────────────────────────────────────────────────────────────────

@router.delete(
    "/{issue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an issue [Admin/Manager]",
)
def delete_issue(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_manager),
):
    """Delete an issue and all its comments. **Admin / Manager only.**"""
    issue = _get_issue_or_404(issue_id, db)
    db.delete(issue)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# ASSIGN ISSUE  (Admin / Manager)
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{issue_id}/assign",
    response_model=IssueResponse,
    summary="Assign an issue to a user [Admin/Manager]",
)
def assign_issue(
    issue_id: int,
    assignee_id: Optional[int] = Query(None, description="User ID to assign (null to unassign)"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_manager),
):
    """
    Assign or unassign an issue.

    - Pass `assignee_id` query param to assign.
    - Omit or set to null to unassign.
    """
    issue = _get_issue_or_404(issue_id, db)

    if assignee_id is not None:
        assignee = db.get(User, assignee_id)
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {assignee_id} not found.",
            )
        issue.assignee_id = assignee_id
    else:
        issue.assignee_id = None

    db.commit()
    db.refresh(issue)
    return issue


# ─────────────────────────────────────────────────────────────────────────────
# UPDATE STATUS  (Admin / Manager / Assignee)
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{issue_id}/status",
    response_model=IssueResponse,
    summary="Update issue status",
)
def update_status(
    issue_id: int,
    new_status: IssueStatus = Query(..., alias="status", description="New issue status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Quickly update an issue's status.

    - **Admin / Manager**: can set any status.
    - **Developer**: can only change status of issues assigned to them.
    """
    issue = _get_issue_or_404(issue_id, db)

    if not _can_modify_issue(issue, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update the status of issues assigned to you.",
        )

    issue.status = new_status
    db.commit()
    db.refresh(issue)
    return issue


# ─────────────────────────────────────────────────────────────────────────────
# LIST ISSUE COMMENTS
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{issue_id}/comments",
    summary="List comments on an issue",
)
def list_issue_comments(
    issue_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List all comments for a given issue (paginated)."""
    issue = _get_issue_or_404(issue_id, db)

    if (
        current_user.role == UserRole.DEVELOPER
        and issue.assignee_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied.",
        )

    query = (
        db.query(Comment)
        .filter(Comment.issue_id == issue_id)
        .order_by(Comment.id)
    )
    return paginate(query, page, page_size)
