from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.auth import verify_access_token
from app.models.enum import UserRole
from app.models.user import User
from app.database import get_db

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)



def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:

    try:
        payload = verify_access_token(token)

        user_id = int(payload.get("sub"))

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    user = db.get(User, user_id)

    if not user:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:

    if not current_user.is_active:

        raise HTTPException(
            status_code=403,
            detail="Inactive account",
        )

    return current_user


def get_current_admin(
    current_user: User = Depends(get_current_active_user),
) -> User:

    if current_user.role != UserRole.ADMIN:

        raise HTTPException(
            status_code=403,
            detail="Admin access required",
        )

    return current_user


def get_current_manager(
    current_user: User = Depends(get_current_active_user),
) -> User:

    if current_user.role not in (
        UserRole.ADMIN,
        UserRole.MANAGER,
    ):

        raise HTTPException(
            status_code=403,
            detail="Manager access required",
        )

    return current_user