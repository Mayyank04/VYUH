"""Authentication router providing registration, login, logout, and session lifecycle endpoints."""

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_session,
    get_current_user,
    get_db,
    verify_csrf_protection,
)
from app.core.config import settings
from app.models.enums import AccountStatus, UserRole
from app.models.session import UserSession
from app.models.user import User
from app.schemas.auth import (
    AuthSuccessResponse,
    LoginRequest,
    RegisterRequest,
    SessionResponse,
    UserResponse,
)
from app.services.audit_service import record_audit_event
from app.services.rate_limiter import auth_rate_limiter, get_client_ip
from app.services.security import (
    generate_csrf_token,
    hash_password,
    normalize_email_address,
    validate_password_strength,
    verify_password,
)
from app.services.session_service import (
    create_user_session,
    get_active_sessions_for_user,
    revoke_all_sessions_for_user,
    revoke_user_session,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(response: Response, raw_session_token: str, csrf_token: str) -> None:
    """Sets HttpOnly session cookie and accessible CSRF cookie."""
    cookie_domain = settings.SESSION_COOKIE_DOMAIN or None
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_session_token,
        max_age=settings.SESSION_LIFETIME_SECONDS,
        httponly=True,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        secure=settings.session_cookie_secure,
        domain=cookie_domain,
        path="/",
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=settings.SESSION_LIFETIME_SECONDS,
        httponly=False,  # Client JavaScript must read this to populate X-CSRF-Token header
        samesite=settings.SESSION_COOKIE_SAMESITE,
        secure=settings.session_cookie_secure,
        domain=cookie_domain,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    """Clears authentication and CSRF cookies."""
    cookie_domain = settings.SESSION_COOKIE_DOMAIN or None
    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/",
        domain=cookie_domain,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        secure=settings.session_cookie_secure,
    )
    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME,
        path="/",
        domain=cookie_domain,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        secure=settings.session_cookie_secure,
    )


@router.post("/register", response_model=AuthSuccessResponse, status_code=status.HTTP_201_CREATED)
async def register_citizen(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Registers a new citizen user. Privileged roles cannot be self-assigned."""
    client_ip = get_client_ip(request)
    user_agent = request.headers.get("user-agent")
    await auth_rate_limiter.check_rate_limit(f"register:{client_ip}", max_requests=settings.AUTH_RATE_LIMIT_PER_MINUTE)

    # Validate password strength
    valid_password, error_msg = validate_password_strength(payload.password)
    if not valid_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)

    # Normalize email
    try:
        normalized_email = normalize_email_address(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    # Check for duplicate registration
    stmt = sa.select(User).where(User.normalized_email == normalized_email)
    existing_user = (await db.execute(stmt)).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address is already registered.",
        )

    # Hash password with Argon2id
    pwd_hash = hash_password(payload.password)

    # Construct user with immutable citizen role default
    new_user = User(
        email=payload.email.strip(),
        normalized_email=normalized_email,
        password_hash=pwd_hash,
        display_name=payload.display_name.strip(),
        role=UserRole.CITIZEN.value,
        account_status=AccountStatus.ACTIVE.value,
    )
    db.add(new_user)
    await db.flush()

    # Create initial server-side session
    session, raw_token = await create_user_session(
        db=db,
        user_id=new_user.id,
        ip_address=client_ip,
        user_agent=user_agent,
    )

    csrf_token = generate_csrf_token()
    _set_auth_cookies(response, raw_token, csrf_token)

    # Record audit log
    await record_audit_event(
        db=db,
        actor_id=new_user.id,
        event_type="auth.register",
        target_id=str(new_user.id),
        outcome="success",
        details="New citizen registration completed",
        ip_address=client_ip,
        user_agent=user_agent,
    )

    return AuthSuccessResponse(
        user=UserResponse.model_validate(new_user),
        message="Registration successful. Account created with Citizen role.",
    )


@router.post("/login", response_model=AuthSuccessResponse)
async def login_user(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Authenticates a user securely using Argon2id and creates a server-side session."""
    client_ip = get_client_ip(request)
    user_agent = request.headers.get("user-agent")
    await auth_rate_limiter.check_rate_limit(f"login:{client_ip}", max_requests=settings.AUTH_RATE_LIMIT_PER_MINUTE)

    try:
        normalized_email = normalize_email_address(payload.email)
    except ValueError:
        # Avoid giving attacker format clues
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        ) from None

    stmt = sa.select(User).where(User.normalized_email == normalized_email, User.deleted_at.is_(None))
    user = (await db.execute(stmt)).scalar_one_or_none()

    if not user or not verify_password(payload.password, user.password_hash):
        await record_audit_event(
            db=db,
            actor_id=user.id if user else None,
            event_type="auth.login_failed",
            target_id=normalized_email,
            outcome="failure",
            details="Invalid credential attempt",
            ip_address=client_ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.account_status != AccountStatus.ACTIVE.value:
        await record_audit_event(
            db=db,
            actor_id=user.id,
            event_type="auth.login_denied",
            target_id=str(user.id),
            outcome="denied",
            details=f"Account status '{user.account_status}' blocked login",
            ip_address=client_ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended or deactivated. Contact security administration.",
        )

    # Update last login time
    user.last_login_at = datetime.now(UTC)

    # Create server-side session
    session, raw_token = await create_user_session(
        db=db,
        user_id=user.id,
        ip_address=client_ip,
        user_agent=user_agent,
    )

    csrf_token = generate_csrf_token()
    _set_auth_cookies(response, raw_token, csrf_token)

    # Reset failed attempts rate limit counter for IP
    auth_rate_limiter.reset_for_key(f"login:{client_ip}")

    # Record audit log
    await record_audit_event(
        db=db,
        actor_id=user.id,
        event_type="auth.login",
        target_id=str(user.id),
        outcome="success",
        details="User successfully authenticated",
        ip_address=client_ip,
        user_agent=user_agent,
    )

    return AuthSuccessResponse(
        user=UserResponse.model_validate(user),
        message="Authentication successful.",
    )


@router.post("/logout")
async def logout_user(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_session: UserSession = Depends(get_current_session),
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf_protection),
):
    """Revokes the active session and clears authentication cookies."""
    client_ip = get_client_ip(request)
    user_agent = request.headers.get("user-agent")

    current_session.revoked_at = datetime.now(UTC)
    _clear_auth_cookies(response)

    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="auth.logout",
        target_id=str(current_session.id),
        outcome="success",
        details="User logged out; session revoked",
        ip_address=client_ip,
        user_agent=user_agent,
    )

    return {"message": "Logged out successfully. Active session revoked."}


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
):
    """Returns the profile of the currently authenticated user."""
    return UserResponse.model_validate(current_user)


@router.get("/sessions", response_model=list[SessionResponse])
async def list_user_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    current_session: UserSession = Depends(get_current_session),
):
    """Lists all active sessions for the current user."""
    sessions = await get_active_sessions_for_user(db=db, user_id=current_user.id)
    results = []
    for s in sessions:
        item = SessionResponse.model_validate(s)
        item.is_current = s.id == current_session.id
        results.append(item)
    return results


@router.delete("/sessions/{session_id}")
async def revoke_single_session(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf_protection),
):
    """Revokes a specific session belonging to the authenticated user."""
    revoked = await revoke_user_session(db=db, session_id=session_id, user_id=current_user.id)
    if not revoked:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found or already revoked.")

    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="auth.session_revoked",
        target_id=str(session_id),
        outcome="success",
        details="Single session revoked by user",
    )
    return {"message": "Session successfully revoked."}


@router.delete("/sessions")
async def revoke_all_other_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    current_session: UserSession = Depends(get_current_session),
    _csrf: None = Depends(verify_csrf_protection),
):
    """Revokes all active sessions for the user except the current one."""
    count = await revoke_all_sessions_for_user(
        db=db, user_id=current_user.id, except_session_id=current_session.id
    )
    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="auth.all_sessions_revoked",
        target_id=str(current_user.id),
        outcome="success",
        details=f"Revoked {count} concurrent sessions",
    )
    return {"message": f"Successfully revoked {count} other sessions.", "revoked_count": count}
