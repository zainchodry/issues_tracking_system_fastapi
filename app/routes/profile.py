"""
Profile Routes
--------------
GET  /api/v1/profile/me        - Get own profile
PUT  /api/v1/profile/me        - Update own profile (partial)
GET  /api/v1/profile/{user_id} - Get any user's profile [Admin / Manager]
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, get_current_manager
from app.database import get_db
from app.models.profile import Profile
from app.models.user import User
from app.schemas.profile import ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/profile", tags=["Profile"])


# ─────────────────────────────────────────────────────────────────────────────
# GET OWN PROFILE
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/me",
    response_model=ProfileResponse,
    summary="Get my profile",
)
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Return the authenticated user's profile."""
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please contact support.",
        )
    return profile


# ─────────────────────────────────────────────────────────────────────────────
# UPDATE OWN PROFILE
# ─────────────────────────────────────────────────────────────────────────────

@router.put(
    "/me",
    response_model=ProfileResponse,
    summary="Update my profile",
)
def update_my_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update the authenticated user's profile.  All fields are optional.
    Only provided fields will be updated (partial update).
    """
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return profile


# ─────────────────────────────────────────────────────────────────────────────
# GET ANY USER'S PROFILE  (Admin / Manager)
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{user_id}",
    response_model=ProfileResponse,
    summary="Get a user's profile [Admin/Manager]",
)
def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_manager),
):
    """Retrieve another user's profile by their user ID. **Admin/Manager only.**"""
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile for user {user_id} not found.",
        )
    return profile
