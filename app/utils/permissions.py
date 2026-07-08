from fastapi import HTTPException

from app.models.enum import UserRole


def require_admin(user):

    if user.role != UserRole.ADMIN:

        raise HTTPException(
            status_code=403,
            detail="Permission denied",
        )


def require_manager(user):

    if user.role not in (
        UserRole.ADMIN,
        UserRole.MANAGER,
    ):

        raise HTTPException(
            status_code=403,
            detail="Permission denied",
        )


def require_owner(owner_id, user):

    if owner_id != user.id:

        raise HTTPException(
            status_code=403,
            detail="Permission denied",
        )