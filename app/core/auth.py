from datetime import datetime, timedelta, timezone
from typing import Any
import jwt
from jwt import InvalidTokenError

from app.config import settings


def create_access_token(
    subject: Any,
) -> str:

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(subject),
        "type": "access",
        "exp": expire,
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def create_refresh_token(
    subject: Any,
) -> str:

    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    payload = {
        "sub": str(subject),
        "type": "refresh",
        "exp": expire,
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_token(
    token: str,
) -> dict:

    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
    )


def verify_access_token(
    token: str,
) -> dict:

    try:

        payload = decode_token(token)

        if payload.get("type") != "access":
            raise ValueError("Invalid access token")

        return payload

    except InvalidTokenError:
        raise ValueError("Invalid or expired token")


def verify_refresh_token(
    token: str,
) -> dict:

    try:

        payload = decode_token(token)

        if payload.get("type") != "refresh":
            raise ValueError("Invalid refresh token")

        return payload

    except InvalidTokenError:
        raise ValueError("Invalid or expired refresh token")