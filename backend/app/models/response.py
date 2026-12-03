"""SQLAlchemy models for Phase 10 Response Desk, Playbooks, Tasks, Approvals, Actions & Victim Guidance."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    GuidanceHandoffStatus,
    ManualActionVerificationStatus,
    PlaybookStatus,
    ResponseApprovalStatus,
    ResponseCaseStatus,
    ResponsePriority,
    ResponseTaskStatus,
)

if TYPE_CHECKING:
    from app.models.incident import IncidentReport
    from app.models.user import User


class ResponsePlaybook(Base):
    """Versioned, human-in-the-loop response playbook (no executable automation)."""

    __tablename__ = "response_playbooks"
    __table_args__ = (
        sa.UniqueConstraint("slug", "version", name="uq_response_playbook_slug_version"),
        sa.Index("ix_response_playbooks_cat_status", "category", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    version: Mapped[int] = mapped_column(sa.Integer, default=1, nullable=False)
    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    category: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(
        sa.String(32), default=PlaybookStatus.DRAFT.value, nullable=False
    )
    steps: Mapped[list[dict[str, Any]]] = mapped_column(sa.JSON, default=list, nullable=False)

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class ResponseCase(Base):
    """Central human-coordinated response case linked to incidents, risk, and playbooks."""

    __tablename__ = "response_cases"
    __table_args__ = (
        sa.Index("ix_response_cases_status_priority", "status", "priority"),
        sa.Index("ix_response_cases_assigned", "assigned_analyst_id"),
        sa.Index("ix_response_cases_org", "organization_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    case_reference: Mapped[str] = mapped_column(
        sa.String(64), unique=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    summary: Mapped[str] = mapped_column(sa.Text, nullable=False)
    status: Mapped[str] = mapped_column(
        sa.String(32), default=ResponseCaseStatus.OPEN.value, nullable=False
    )
    priority: Mapped[str] = mapped_column(
        sa.String(32), default=ResponsePriority.MODERATE.value, nullable=False
    )
    priority_rationale: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)

    assigned_analyst_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True
    )
    playbook_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_playbooks.id", ondelete="SET NULL"), nullable=True
    )
    playbook_version_snapshot: Mapped[dict[str, Any] | None] = mapped_column(sa.JSON, nullable=True)
    completed_playbook_steps: Mapped[list[str]] = mapped_column(
        sa.JSON, default=list, nullable=False
    )
    objectives: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    outcome_summary: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    closure_rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    closed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reopen_history: Mapped[list[dict[str, Any]]] = mapped_column(
        sa.JSON, default=list, nullable=False
    )

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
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

    assigned_analyst: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_analyst_id])
    incident_links: Mapped[list["ResponseCaseIncident"]] = relationship(
        "ResponseCaseIncident", back_populates="response_case", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["ResponseTask"]] = relationship(
        "ResponseTask",
        back_populates="response_case",
        cascade="all, delete-orphan",
        order_by="asc(ResponseTask.created_at)",
    )
    approvals: Mapped[list["ResponseApproval"]] = relationship(
        "ResponseApproval",
        back_populates="response_case",
        cascade="all, delete-orphan",
        order_by="desc(ResponseApproval.requested_at)",
    )
    actions: Mapped[list["ResponseActionRecord"]] = relationship(
        "ResponseActionRecord",
        back_populates="response_case",
        cascade="all, delete-orphan",
        order_by="desc(ResponseActionRecord.executed_at)",
    )
    guidance_records: Mapped[list["VictimGuidanceRecord"]] = relationship(
        "VictimGuidanceRecord",
        back_populates="response_case",
        cascade="all, delete-orphan",
        order_by="desc(VictimGuidanceRecord.created_at)",
    )
    timeline_events: Mapped[list["ResponseTimelineEvent"]] = relationship(
        "ResponseTimelineEvent",
        back_populates="response_case",
        cascade="all, delete-orphan",
        order_by="desc(ResponseTimelineEvent.created_at)",
    )


class ResponseCaseIncident(Base):
    """Links one or more IncidentReports to a ResponseCase without duplicating narratives."""

    __tablename__ = "response_case_incidents"
    __table_args__ = (
        sa.UniqueConstraint("case_id", "incident_id", name="uq_response_case_incident"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    incident_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    link_rationale: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)
    linked_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    linked_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    response_case: Mapped["ResponseCase"] = relationship("ResponseCase", back_populates="incident_links")
    incident: Mapped["IncidentReport"] = relationship("IncidentReport")


class ResponseTask(Base):
    """Human-assigned response task with dependency & completion verification guards."""

    __tablename__ = "response_tasks"
    __table_args__ = (
        sa.Index("ix_response_tasks_case_status", "case_id", "status"),
        sa.Index("ix_response_tasks_assigned", "assigned_to_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    task_reference: Mapped[str] = mapped_column(sa.String(64), unique=True, nullable=False)
    case_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_cases.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(
        sa.String(32), default=ResponseTaskStatus.PENDING.value, nullable=False
    )
    priority: Mapped[str] = mapped_column(
        sa.String(32), default=ResponsePriority.MODERATE.value, nullable=False
    )

    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    due_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    is_mandatory: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    playbook_step_key: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    depends_on_task_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_tasks.id", ondelete="SET NULL"), nullable=True
    )
    requires_approval: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    requires_evidence: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)

    completion_notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    evidence_reference: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    completed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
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

    response_case: Mapped["ResponseCase"] = relationship("ResponseCase", back_populates="tasks")


class ResponseApproval(Base):
    """Explicit human authorization record (enforces no self-approval)."""

    __tablename__ = "response_approvals"
    __table_args__ = (
        sa.Index("ix_response_approvals_case_status", "case_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    approval_reference: Mapped[str] = mapped_column(sa.String(64), unique=True, nullable=False)
    case_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_cases.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_tasks.id", ondelete="SET NULL"), nullable=True
    )
    action_summary: Mapped[str] = mapped_column(sa.String(512), nullable=False)
    action_fingerprint: Mapped[str] = mapped_column(sa.String(64), nullable=False)

    requested_by_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    approver_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        sa.String(32), default=ResponseApprovalStatus.PENDING.value, nullable=False
    )
    request_rationale: Mapped[str] = mapped_column(sa.Text, nullable=False)
    decision_rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    response_case: Mapped["ResponseCase"] = relationship("ResponseCase", back_populates="approvals")


class ResponseActionRecord(Base):
    """Record of a manual action performed OUTSIDE VYUH, with separate verification state."""

    __tablename__ = "response_action_records"
    __table_args__ = (
        sa.Index("ix_response_actions_case_verif", "case_id", "verification_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    action_reference: Mapped[str] = mapped_column(sa.String(64), unique=True, nullable=False)
    case_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_cases.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_tasks.id", ondelete="SET NULL"), nullable=True
    )
    approval_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_approvals.id", ondelete="SET NULL"), nullable=True
    )

    action_type: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    external_system: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    execution_method: Mapped[str] = mapped_column(
        sa.String(64), default="manual_external_execution", nullable=False
    )
    executed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    executed_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    external_reference_number: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    outcome_notes: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)

    verification_status: Mapped[str] = mapped_column(
        sa.String(32),
        default=ManualActionVerificationStatus.PENDING_VERIFICATION.value,
        nullable=False,
    )
    verified_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    verification_notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    evidence_reference: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    response_case: Mapped["ResponseCase"] = relationship("ResponseCase", back_populates="actions")


class VictimGuidanceRecord(Base):
    """Prepared victim protection guidance with verified official resources (no auto-send)."""

    __tablename__ = "victim_guidance_records"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="SET NULL"), nullable=True
    )
    category: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    language: Mapped[str] = mapped_column(sa.String(16), default="en", nullable=False)
    template_version: Mapped[str] = mapped_column(sa.String(16), default="v1.0", nullable=False)
    guidance_title: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    guidance_steps: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    official_resources: Mapped[list[dict[str, str]]] = mapped_column(
        sa.JSON, default=list, nullable=False
    )
    custom_notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    handoff_status: Mapped[str] = mapped_column(
        sa.String(32), default=GuidanceHandoffStatus.PREPARED.value, nullable=False
    )
    prepared_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    handed_off_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    response_case: Mapped["ResponseCase"] = relationship(
        "ResponseCase", back_populates="guidance_records"
    )


class ResponseTimelineEvent(Base):
    """Immutable chronological response timeline event."""

    __tablename__ = "response_timeline_events"
    __table_args__ = (
        sa.Index("ix_response_timeline_case_time", "case_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("response_cases.id", ondelete="CASCADE"), nullable=False
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    response_case: Mapped["ResponseCase"] = relationship(
        "ResponseCase", back_populates="timeline_events"
    )
