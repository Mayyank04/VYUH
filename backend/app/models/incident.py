"""SQLAlchemy models for Phase 4 Incident Reporting, Indicators, Timeline, and Analyst Triage."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import IncidentCategory, IncidentChannel, IncidentPriority, IncidentStatus, ReportNoteType

if TYPE_CHECKING:
    from app.models.evidence import EvidenceItem
    from app.models.user import User


class IncidentReport(Base):
    """Represents a structured cyber fraud or threat incident report."""

    __tablename__ = "incident_reports"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    report_reference: Mapped[str] = mapped_column(
        sa.String(32), unique=True, index=True, nullable=False
    )
    reporter_user_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    category: Mapped[str] = mapped_column(
        sa.String(64), default=IncidentCategory.PHISHING.value, index=True, nullable=False
    )
    category_other_description: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)

    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    incident_time: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    timezone: Mapped[str] = mapped_column(sa.String(64), default="UTC", nullable=False)
    ongoing: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)

    # Ingress Channel & Suspect Profile
    channel: Mapped[str] = mapped_column(
        sa.String(64), default=IncidentChannel.OTHER.value, nullable=False
    )
    affected_service: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    suspected_sender: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    message_content: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    target_url: Mapped[str | None] = mapped_column(sa.String(4096), nullable=True)

    # Impact & Loss (Strictly Optional & Minimization Compliant)
    financial_loss_occurred: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    estimated_loss_amount: Mapped[float | None] = mapped_column(
        sa.Numeric(12, 2, asdecimal=False), nullable=True
    )
    currency: Mapped[str] = mapped_column(sa.String(10), default="INR", nullable=False)
    payment_method: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    transaction_time: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    funds_recovered: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    account_access_affected: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    personal_data_exposed: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    device_affected: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)

    # Optional Contact Info
    contact_email: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)

    # Workflow & Governance
    status: Mapped[str] = mapped_column(
        sa.String(32), default=IncidentStatus.SUBMITTED.value, index=True, nullable=False
    )
    priority: Mapped[str] = mapped_column(
        sa.String(32), default=IncidentPriority.NORMAL.value, index=True, nullable=False
    )
    priority_reason: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    assigned_analyst_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    report_summary: Mapped[str] = mapped_column(sa.Text, nullable=False)
    redaction_status: Mapped[str] = mapped_column(sa.String(32), default="clean", nullable=False)

    submitted_at: Mapped[datetime] = mapped_column(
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
    reporter: Mapped["User | None"] = relationship(
        "User", foreign_keys=[reporter_user_id], back_populates="reported_incidents"
    )
    assigned_analyst: Mapped["User | None"] = relationship(
        "User", foreign_keys=[assigned_analyst_id], back_populates="assigned_incidents"
    )
    indicators: Mapped[list["IncidentReportIndicator"]] = relationship(
        "IncidentReportIndicator",
        back_populates="report",
        cascade="all, delete-orphan",
    )
    timeline: Mapped[list["IncidentReportTimelineEvent"]] = relationship(
        "IncidentReportTimelineEvent",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="IncidentReportTimelineEvent.event_time.asc()",
    )
    notes: Mapped[list["IncidentReportNote"]] = relationship(
        "IncidentReportNote",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="desc(IncidentReportNote.created_at)",
    )
    assignments: Mapped[list["IncidentReportAssignment"]] = relationship(
        "IncidentReportAssignment",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="desc(IncidentReportAssignment.assigned_at)",
    )
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(
        "EvidenceItem",
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="desc(EvidenceItem.created_at)",
    )


class IncidentReportIndicator(Base):
    """Extracted observable security indicator linked to an incident report with provenance tracking."""

    __tablename__ = "incident_report_indicators"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )

    indicator_type: Mapped[str] = mapped_column(sa.String(32), index=True, nullable=False)
    raw_value: Mapped[str] = mapped_column(sa.Text, nullable=False)
    normalized_value: Mapped[str] = mapped_column(sa.String(1024), index=True, nullable=False)
    defanged_value: Mapped[str] = mapped_column(sa.String(1024), nullable=False)

    source_field: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    context_snippet: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    confidence: Mapped[str] = mapped_column(sa.String(32), default="medium", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationship
    report: Mapped["IncidentReport"] = relationship("IncidentReport", back_populates="indicators")


class IncidentReportTimelineEvent(Base):
    """Auditable chronological event log in an incident report lifecycle."""

    __tablename__ = "incident_report_timeline"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    event_type: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)

    event_time: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    report: Mapped["IncidentReport"] = relationship("IncidentReport", back_populates="timeline")
    actor: Mapped["User | None"] = relationship("User")


class IncidentReportNote(Base):
    """Private internal investigation and triage notes (visible only to analysts and admins)."""

    __tablename__ = "incident_report_notes"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    note_type: Mapped[str] = mapped_column(
        sa.String(64), default=ReportNoteType.INTERNAL_TRIAGE.value, nullable=False
    )
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    report: Mapped["IncidentReport"] = relationship("IncidentReport", back_populates="notes")
    author: Mapped["User | None"] = relationship("User")


class IncidentReportAssignment(Base):
    """Assignment record linking an analyst to an incident report."""

    __tablename__ = "incident_report_assignments"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analyst_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assigned_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    reason: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    status: Mapped[str] = mapped_column(sa.String(32), default="active", nullable=False)

    assigned_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    report: Mapped["IncidentReport"] = relationship("IncidentReport", back_populates="assignments")
    analyst: Mapped["User | None"] = relationship("User", foreign_keys=[analyst_id])
    assigned_by: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_by_id])
