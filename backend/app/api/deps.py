"""Centralized FastAPI dependencies for authentication, RBAC, and CSRF protection."""

import secrets
from collections.abc import Callable

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.session import UserSession
from app.models.user import User
from app.services.session_service import validate_session_token


async def get_current_session_and_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
    cookie_token: str | None = Cookie(default=None, alias=settings.SESSION_COOKIE_NAME),
    auth_header: str | None = Header(default=None, alias="Authorization"),
) -> tuple[UserSession, User]:
    """Validates the session token from HttpOnly cookie or Authorization Bearer header."""
    raw_token = cookie_token
    if not raw_token and auth_header and auth_header.startswith("Bearer "):
        raw_token = auth_header.split(" ", 1)[1].strip()

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. No active session token found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    session, user = await validate_session_token(db=db, raw_token=raw_token)
    if not session or not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or has been revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return session, user


async def get_current_user(
    session_and_user: tuple[UserSession, User] = Depends(get_current_session_and_user),
) -> User:
    """Extracts the authenticated User instance."""
    return session_and_user[1]


async def get_optional_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
    cookie_token: str | None = Cookie(default=None, alias=settings.SESSION_COOKIE_NAME),
    auth_header: str | None = Header(default=None, alias="Authorization"),
) -> User | None:
    """Returns the authenticated User if a valid session exists, or None for unauthenticated requests."""
    raw_token = cookie_token
    if not raw_token and auth_header and auth_header.startswith("Bearer "):
        raw_token = auth_header.split(" ", 1)[1].strip()

    if not raw_token:
        return None

    try:
        session, user = await validate_session_token(db=db, raw_token=raw_token)
        return user if session and user else None
    except Exception:
        return None


async def get_current_session(
    session_and_user: tuple[UserSession, User] = Depends(get_current_session_and_user),
) -> UserSession:
    """Extracts the active UserSession instance."""
    return session_and_user[0]


def require_role(*allowed_roles: UserRole) -> Callable:
    """Factory creating an authorization dependency enforcing specific roles."""
    allowed_values = {role.value for role in allowed_roles}

    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role in: {list(allowed_values)}.",
            )
        return current_user

    return role_checker


# Role-based dependency shortcuts
require_citizen = require_role(UserRole.CITIZEN, UserRole.ANALYST, UserRole.ADMINISTRATOR)
require_analyst = require_role(UserRole.ANALYST, UserRole.ADMINISTRATOR)
require_administrator = require_role(UserRole.ADMINISTRATOR)


async def verify_csrf_protection(
    request: Request,
    session_cookie: str | None = Cookie(default=None, alias=settings.SESSION_COOKIE_NAME),
    csrf_cookie: str | None = Cookie(default=None, alias=settings.CSRF_COOKIE_NAME),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
    """Verifies CSRF token header against cookie on state-changing HTTP operations when cookie session is active."""
    if request.method in {"POST", "PUT", "DELETE", "PATCH"}:
        # Safe public endpoints like login and registration generate tokens rather than verifying existing ones
        path = request.url.path
        if path.endswith("/auth/login") or path.endswith("/auth/register"):
            return

        # If Authorization header is used directly without session cookie, CSRF check is not applicable
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer ") and not session_cookie:
            return

        # If no session cookie exists (e.g. unauthenticated request), CSRF is not required
        if not session_cookie:
            return

        if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token validation failed or missing.",
            )
