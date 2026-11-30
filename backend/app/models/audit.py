"""SQLAlchemy model for Security Audit Logging."""

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuditLog(Base):
    """Captures security-relevant operational and authentication events."""

    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(sa.Uuid, index=True, nullable=True)
    event_type: Mapped[str] = mapped_column(sa.String(64), index=True, nullable=False)
    target_id: Mapped[str | None] = mapped_column(sa.String(64), index=True, nullable=True)
    outcome: Mapped[str] = mapped_column(sa.String(32), nullable=False)  # success, failure, denied
    details: Mapped[str | None] = mapped_column(sa.String(2000), nullable=True)

    ip_address: Mapped[str | None] = mapped_column(sa.String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True, nullable=False
    )
