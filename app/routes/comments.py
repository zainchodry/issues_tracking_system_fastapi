"""
Comment Routes
--------------
POST   /api/v1/comments/               - Add a comment to an issue
GET    /api/v1/comments/{comment_id}   - Get a single comment
PUT    /api/v1/comments/{comment_id}   - Edit own comment
DELETE /api/v1/comments/{comment_id}   - Delete own comment (or admin)
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.database import get_db
from app.models.comment import Comment
from app.models.enum import UserRole
from app.models.issue import Issue
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse, CommentUpdate

router = APIRouter(prefix="/comments", tags=["Comments"])


def _get_comment_or_404(comment_id: int, db: Session) -> Comment:
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Comment {comment_id} not found.",
        )
    return comment


# ─────────────────────────────────────────────────────────────────────────────
# ADD COMMENT
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to an issue",
)
def create_comment(
    issue_id: int = Query(..., description="ID of the issue to comment on"),
    payload: CommentCreate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Post a comment on an issue.

    - **Developer**: can only comment on issues assigned to them.
    - **Admin / Manager**: can comment on any issue.
    """
    issue = db.get(Issue, issue_id)
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found.",
        )

    # Developers may only comment on their assigned issues
    if (
        current_user.role == UserRole.DEVELOPER
        and issue.assignee_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only comment on issues assigned to you.",
        )

    comment = Comment(
        content=payload.content,
        issue_id=issue_id,
        author_id=current_user.id,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


# ─────────────────────────────────────────────────────────────────────────────
# GET COMMENT
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{comment_id}",
    response_model=CommentResponse,
    summary="Get a single comment",
)
def get_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve a single comment by its ID."""
    comment = _get_comment_or_404(comment_id, db)

    # Developers can only read comments on their own issues
    if current_user.role == UserRole.DEVELOPER:
        issue = db.get(Issue, comment.issue_id)
        if issue and issue.assignee_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied.",
            )

    return comment


# ─────────────────────────────────────────────────────────────────────────────
# EDIT COMMENT
# ─────────────────────────────────────────────────────────────────────────────

@router.put(
    "/{comment_id}",
    response_model=CommentResponse,
    summary="Edit your own comment",
)
def update_comment(
    comment_id: int,
    payload: CommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update the content of a comment.
    Only the comment author or an Admin can edit it.
    """
    comment = _get_comment_or_404(comment_id, db)

    if comment.author_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own comments.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(comment, field, value)

    db.commit()
    db.refresh(comment)
    return comment


# ─────────────────────────────────────────────────────────────────────────────
# DELETE COMMENT
# ─────────────────────────────────────────────────────────────────────────────

@router.delete(
    "/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a comment (author or admin)",
)
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Delete a comment.
    Only the comment author or an Admin can delete it.
    """
    comment = _get_comment_or_404(comment_id, db)

    if comment.author_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own comments.",
        )

    db.delete(comment)
    db.commit()
