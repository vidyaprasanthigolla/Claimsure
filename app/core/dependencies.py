from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.logging import security_logger
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repo import UserRepository

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/token",
    auto_error=False,
)


def get_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and validate the authenticated active user from a Bearer JWT."""
    if not token:
        security_logger.warning("Missing bearer token on protected endpoint.")
        raise AuthenticationError("Authentication credentials were not provided.")

    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError) as exc:
        raise AuthenticationError("Invalid token subject.") from exc

    user = UserRepository(db).get_by_id(user_id)
    if not user:
        security_logger.warning("Token references non-existent user_id=%s", user_id)
        raise AuthenticationError("Authenticated user no longer exists.")
    if not user.is_active:
        security_logger.warning("Inactive user attempted access user_id=%s", user_id)
        raise AuthenticationError("User account is inactive.")
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    """Dependency factory enforcing backend role-based access control."""

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            security_logger.warning(
                "Permission denied user_id=%s role=%s required=%s",
                current_user.id,
                current_user.role.value,
                [r.value for r in allowed_roles],
            )
            raise PermissionDeniedError(
                "You do not have permission to perform this action."
            )
        return current_user

    return _role_checker
