"""
User Management Routes  (Admin only)
--------------------------------------
GET    /api/v1/users/              - List all users (paginated)
POST   /api/v1/users/              - Create a user (admin)
GET    /api/v1/users/me            - Get own account info
GET    /api/v1/users/{user_id}     - Get a specific user
PUT    /api/v1/users/{user_id}     - Update a user (admin)
DELETE /api/v1/users/{user_id}     - Delete a user (admin)
PATCH  /api/v1/users/{user_id}/toggle-active  - Activate/deactivate (admin)
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, get_current_admin
from app.core.security import hash_password, validate_password_strength
from app.database import get_db
from app.models.profile import Profile
from app.models.user import User
from app.schemas.user import UserCreate, UserListResponse, UserResponse, UserUpdate
from app.utils.pagination import paginate

router = APIRouter(prefix="/users", tags=["Users"])


# ─────────────────────────────────────────────────────────────────────────────
# LIST USERS  (Admin)
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/",
    summary="List all users [Admin]",
)
def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """
    Retrieve a paginated list of all users.  **Admin only.**
    """
    query = db.query(User).order_by(User.id)
    return paginate(query, page, page_size)


# ─────────────────────────────────────────────────────────────────────────────
# GET OWN INFO
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get my account details",
)
def get_me(current_user: User = Depends(get_current_active_user)):
    """Return the authenticated user's full details including profile."""
    return current_user


# ─────────────────────────────────────────────────────────────────────────────
# CREATE USER  (Admin)
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user [Admin]",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """
    Create a new user account. **Admin only.**
    Also creates a linked profile automatically.
    """

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already in use.",
        )
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken.",
        )

    if not validate_password_strength(payload.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password too weak.",
        )

    user = User(
        username=payload.username,
        email=payload.email,
        password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()

    profile = Profile(
        user_id=user.id,
        first_name=payload.first_name,
        last_name=payload.last_name,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    return user


# ─────────────────────────────────────────────────────────────────────────────
# GET USER BY ID
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID [Admin]",
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Retrieve a single user by their ID.  **Admin only.**"""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found.",
        )
    return user


# ─────────────────────────────────────────────────────────────────────────────
# UPDATE USER  (Admin)
# ─────────────────────────────────────────────────────────────────────────────

@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user [Admin]",
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Update username, email, role, or active status. **Admin only.**"""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found.",
        )

    update_data = payload.model_dump(exclude_unset=True)

    # Check uniqueness if changing email / username
    if "email" in update_data:
        conflict = (
            db.query(User)
            .filter(User.email == update_data["email"], User.id != user_id)
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use.",
            )

    if "username" in update_data:
        conflict = (
            db.query(User)
            .filter(User.username == update_data["username"], User.id != user_id)
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken.",
            )

    for field, value in update_data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


# ─────────────────────────────────────────────────────────────────────────────
# DELETE USER  (Admin)
# ─────────────────────────────────────────────────────────────────────────────

@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user [Admin]",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Permanently delete a user. **Admin only.** Cannot delete yourself."""
    if user_id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account.",
        )

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found.",
        )

    db.delete(user)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# TOGGLE ACTIVE STATUS  (Admin)
# ─────────────────────────────────────────────────────────────────────────────

@router.patch(
    "/{user_id}/toggle-active",
    response_model=UserResponse,
    summary="Toggle user active status [Admin]",
)
def toggle_active(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Activate or deactivate a user account.  **Admin only.**"""
    if user_id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account.",
        )

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found.",
        )

    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user
