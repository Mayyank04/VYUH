"""SQLAlchemy model for User accounts."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import AccountStatus, UserRole

if TYPE_CHECKING:
    from app.models.evidence import EvidenceItem
    from app.models.incident import IncidentReport
    from app.models.organization import OrganizationMembership
    from app.models.scan import Scan
    from app.models.session import UserSession


class User(Base):
    """Represents an authenticated user within the VYUH platform."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    normalized_email: Mapped[str] = mapped_column(
        sa.String(255), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    role: Mapped[str] = mapped_column(
        sa.String(32), default=UserRole.CITIZEN.value, index=True, nullable=False
    )
    account_status: Mapped[str] = mapped_column(
        sa.String(32), default=AccountStatus.ACTIVE.value, index=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    # Relationships
    sessions: Mapped[list["UserSession"]] = relationship(
        "UserSession", back_populates="user", cascade="all, delete-orphan"
    )
    memberships: Mapped[list["OrganizationMembership"]] = relationship(
        "OrganizationMembership", back_populates="user", cascade="all, delete-orphan"
    )
    scans: Mapped[list["Scan"]] = relationship(
        "Scan", back_populates="user"
    )
    reported_incidents: Mapped[list["IncidentReport"]] = relationship(
        "IncidentReport", foreign_keys="IncidentReport.reporter_user_id", back_populates="reporter"
    )
    assigned_incidents: Mapped[list["IncidentReport"]] = relationship(
        "IncidentReport", foreign_keys="IncidentReport.assigned_analyst_id", back_populates="assigned_analyst"
    )
    uploaded_evidence: Mapped[list["EvidenceItem"]] = relationship(
        "EvidenceItem", back_populates="uploader"
    )

    def is_active(self) -> bool:
        """Determines if the account is in an operational active state."""
        return self.account_status == AccountStatus.ACTIVE.value and self.deleted_at is None
