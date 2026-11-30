"""SQLAlchemy models for Phase 5 Secure Evidence Vault & Chain of Custody."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import EvidenceCategory, EvidenceStatus, IntegrityStatus

if TYPE_CHECKING:
    from app.models.incident import IncidentReport
    from app.models.user import User


class EvidenceItem(Base):
    """Represents a securely preserved evidence artifact associated with an incident report."""

    __tablename__ = "evidence_items"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    evidence_reference: Mapped[str] = mapped_column(
        sa.String(32), unique=True, index=True, nullable=False
    )
    incident_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    uploader_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    uploader_role: Mapped[str] = mapped_column(sa.String(32), default="citizen", nullable=False)

    # File identification & metadata
    original_filename: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    file_extension: Mapped[str] = mapped_column(sa.String(16), nullable=False)
    detected_mime_type: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    storage_path: Mapped[str] = mapped_column(sa.String(512), nullable=False)

    # Forensic integrity & encryption
    sha256_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False, index=True)
    is_encrypted: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)
    encryption_algorithm: Mapped[str] = mapped_column(
        sa.String(32), default="AES-256-GCM", nullable=False
    )

    # Categorization & provenance
    evidence_category: Mapped[str] = mapped_column(
        sa.String(64), default=EvidenceCategory.OTHER.value, index=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    source_description: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    collection_method: Mapped[str] = mapped_column(
        sa.String(100), default="user_upload", nullable=False
    )

    # Status & governance lifecycle
    status: Mapped[str] = mapped_column(
        sa.String(32), default=EvidenceStatus.PRESERVED.value, index=True, nullable=False
    )
    integrity_status: Mapped[str] = mapped_column(
        sa.String(32), default=IntegrityStatus.UNVERIFIED.value, index=True, nullable=False
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    redaction_state: Mapped[str] = mapped_column(sa.String(32), default="original", nullable=False)

    # Flags & deletion review
    flagged: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    flag_reason: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    deletion_requested: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    deletion_request_reason: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    deletion_requested_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    # Relationships
    incident: Mapped["IncidentReport"] = relationship("IncidentReport", back_populates="evidence_items")
    uploader: Mapped["User | None"] = relationship("User", back_populates="uploaded_evidence")
    custody_events: Mapped[list["EvidenceCustodyEvent"]] = relationship(
        "EvidenceCustodyEvent",
        back_populates="evidence",
        cascade="all, delete-orphan",
        order_by="EvidenceCustodyEvent.sequence_number.asc()",
    )


class EvidenceCustodyEvent(Base):
    """Immutable, append-only chain-of-custody event log with cryptographic hash linking."""

    __tablename__ = "evidence_custody_events"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("evidence_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    actor_role: Mapped[str] = mapped_column(sa.String(32), default="citizen", nullable=False)
    action: Mapped[str] = mapped_column(sa.String(64), nullable=False, index=True)

    event_time: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(sa.String(500), nullable=True)

    # Hash-chain integrity fields
    previous_event_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    event_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False, index=True)
    sequence_number: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)

    # JSON or structured diff text
    details: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Relationships
    evidence: Mapped["EvidenceItem"] = relationship("EvidenceItem", back_populates="custody_events")
    actor: Mapped["User | None"] = relationship("User")
