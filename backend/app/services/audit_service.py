"""Security audit logging service."""

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog

logger = logging.getLogger("vyuh.audit")


async def record_audit_event(
    db: AsyncSession,
    event_type: str,
    outcome: str,
    actor_id: uuid.UUID | None = None,
    target_id: str | None = None,
    details: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditLog:
    """Records an immutable security audit event both to the database and structured logger."""
    entry = AuditLog(
        actor_id=actor_id,
        event_type=event_type,
        target_id=target_id,
        outcome=outcome,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(entry)
    await db.flush()

    logger.info(
        "AUDIT: event=%s outcome=%s actor=%s target=%s ip=%s",
        event_type,
        outcome,
        actor_id,
        target_id,
        ip_address,
    )
    return entry
