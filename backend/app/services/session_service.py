"""Server-side session management service."""

import uuid
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.enums import AccountStatus
from app.models.session import UserSession
from app.models.user import User
from app.services.security import generate_session_token, hash_session_token


async def create_user_session(
    db: AsyncSession,
    user_id: uuid.UUID,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[UserSession, str]:
    """Creates a new server-side session, returning the persisted session model and raw secret token."""
    raw_token = generate_session_token()
    token_hash = hash_session_token(raw_token)
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.SESSION_LIFETIME_SECONDS)

    session = UserSession(
        user_id=user_id,
        session_token_hash=token_hash,
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(session)
    await db.flush()
    return session, raw_token


async def validate_session_token(
    db: AsyncSession,
    raw_token: str,
) -> tuple[UserSession | None, User | None]:
    """Validates an incoming session token, ensuring it is unrevoked, unexpired, and associated with an active user."""
    token_hash = hash_session_token(raw_token)
    now = datetime.now(UTC)

    stmt = (
        sa.select(UserSession)
        .options(selectinload(UserSession.user))
        .where(
            UserSession.session_token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session:
        return None, None

    user = session.user
    if not user or user.account_status != AccountStatus.ACTIVE.value or user.deleted_at is not None:
        return None, None

    # Update last seen timestamp
    session.last_seen_at = now
    await db.flush()

    return session, user


async def rotate_user_session(
    db: AsyncSession,
    current_session: UserSession,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[UserSession, str]:
    """Revokes the current session and issues a fresh session token to prevent session fixation."""
    current_session.revoked_at = datetime.now(UTC)
    await db.flush()

    return await create_user_session(
        db=db,
        user_id=current_session.user_id,
        ip_address=ip_address or current_session.ip_address,
        user_agent=user_agent or current_session.user_agent,
    )


async def revoke_user_session(
    db: AsyncSession,
    session_id: uuid.UUID,
    user_id: uuid.UUID,
) -> bool:
    """Revokes a specific session belonging to the specified user."""
    stmt = (
        sa.update(UserSession)
        .where(
            UserSession.id == session_id,
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )
    result = await db.execute(stmt)
    return result.rowcount > 0


async def revoke_all_sessions_for_user(
    db: AsyncSession,
    user_id: uuid.UUID,
    except_session_id: uuid.UUID | None = None,
) -> int:
    """Revokes all active sessions for a user, optionally exempting the current active session."""
    conditions = [
        UserSession.user_id == user_id,
        UserSession.revoked_at.is_(None),
    ]
    if except_session_id:
        conditions.append(UserSession.id != except_session_id)

    stmt = (
        sa.update(UserSession)
        .where(*conditions)
        .values(revoked_at=datetime.now(UTC))
    )
    result = await db.execute(stmt)
    return result.rowcount


async def get_active_sessions_for_user(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> list[UserSession]:
    """Retrieves all non-revoked, unexpired sessions for an authenticated user."""
    now = datetime.now(UTC)
    stmt = (
        sa.select(UserSession)
        .where(
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
        .order_by(UserSession.created_at.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())
