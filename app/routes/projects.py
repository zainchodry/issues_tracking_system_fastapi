"""
Project Routes
--------------
GET    /api/v1/projects/              - List projects (own projects for non-admin; all for admin)
POST   /api/v1/projects/              - Create a project (Admin / Manager)
GET    /api/v1/projects/{project_id}  - Get project detail
PUT    /api/v1/projects/{project_id}  - Update project (owner or admin)
DELETE /api/v1/projects/{project_id}  - Delete project (owner or admin)
GET    /api/v1/projects/{project_id}/issues - List all issues under a project
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, get_current_manager
from app.database import get_db
from app.models.enum import UserRole
from app.models.issue import Issue
from app.models.project import Project
from app.models.user import User
from app.schemas.issue import IssueResponse
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.utils.pagination import paginate

router = APIRouter(prefix="/projects", tags=["Projects"])


def _get_project_or_404(project_id: int, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found.",
        )
    return project


def _require_project_access(project: Project, user: User):
    """Ensure user is owner or admin."""
    if project.owner_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this project.",
        )


# ─────────────────────────────────────────────────────────────────────────────
# LIST PROJECTS
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/",
    summary="List projects",
)
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    - **Admin**: sees all projects.
    - **Manager / Developer**: sees only projects they own.
    """
    query = db.query(Project).order_by(Project.id)

    if current_user.role != UserRole.ADMIN:
        query = query.filter(Project.owner_id == current_user.id)

    return paginate(query, page, page_size)


# ─────────────────────────────────────────────────────────────────────────────
# CREATE PROJECT  (Admin / Manager)
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project [Admin/Manager]",
)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_manager),
):
    """
    Create a new project. The authenticated user becomes the owner.
    **Admin / Manager only.**
    """
    project = Project(
        title=payload.title,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


# ─────────────────────────────────────────────────────────────────────────────
# GET PROJECT
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get a project by ID",
)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve details of a specific project."""
    project = _get_project_or_404(project_id, db)

    # Non-admins can only view their own projects
    if current_user.role != UserRole.ADMIN and project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project.",
        )

    return project


# ─────────────────────────────────────────────────────────────────────────────
# UPDATE PROJECT
# ─────────────────────────────────────────────────────────────────────────────

@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project (owner or admin)",
)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update project title/description.  Only the owner or an admin can do this."""
    project = _get_project_or_404(project_id, db)
    _require_project_access(project, current_user)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


# ─────────────────────────────────────────────────────────────────────────────
# DELETE PROJECT
# ─────────────────────────────────────────────────────────────────────────────

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project (owner or admin)",
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a project and all its associated issues / comments. Owner or admin only."""
    project = _get_project_or_404(project_id, db)
    _require_project_access(project, current_user)

    db.delete(project)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# LIST PROJECT ISSUES
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{project_id}/issues",
    summary="List all issues in a project",
)
def list_project_issues(
    project_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve paginated issues belonging to a project."""
    project = _get_project_or_404(project_id, db)

    if current_user.role != UserRole.ADMIN and project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project.",
        )

    query = (
        db.query(Issue)
        .filter(Issue.project_id == project_id)
        .order_by(Issue.id)
    )
    return paginate(query, page, page_size)
