"""SQLAlchemy models for Phase 8 Risk Engine, Assessment History, and Analyst Overrides."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    ConfidenceLevel,
    RiskLevel,
    RiskOverrideAction,
    RiskSubjectType,
    RiskUrgencyLevel,
)

if TYPE_CHECKING:
    from app.models.user import User


class RiskAssessment(Base):
    """Authoritative deterministic risk assessment for an Incident, Entity, or Campaign."""

    __tablename__ = "risk_assessments"
    __table_args__ = (
        sa.UniqueConstraint("subject_type", "subject_id", name="uq_risk_assessments_subject"),
        sa.Index("ix_risk_assessments_band_score", "risk_band", "composite_score"),
        sa.Index("ix_risk_assessments_urgency", "urgency_level", "urgency_score"),
        sa.Index("ix_risk_assessments_stale", "is_stale"),
        sa.Index("ix_risk_assessments_assessed_at", "assessed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    assessment_reference: Mapped[str] = mapped_column(
        sa.String(64), unique=True, index=True, nullable=False
    )
    subject_type: Mapped[str] = mapped_column(
        sa.String(32), default=RiskSubjectType.INCIDENT.value, nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, nullable=False)
    subject_reference: Mapped[str] = mapped_column(sa.String(64), nullable=False)

    # Engine metadata & idempotency fingerprint
    engine_version: Mapped[str] = mapped_column(sa.String(32), default="v1.0.0", nullable=False)
    input_fingerprint: Mapped[str] = mapped_column(sa.String(64), nullable=False)

    # Multi-dimensional scores (0-100)
    threat_severity_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    exposure_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    impact_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    corroboration_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    # Composite output (never mutated by analyst overrides)
    composite_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    risk_band: Mapped[str] = mapped_column(
        sa.String(32), default=RiskLevel.INFORMATIONAL.value, nullable=False
    )

    # Distinct Confidence & Urgency dimensions
    confidence_score: Mapped[float] = mapped_column(sa.Float, default=0.0, nullable=False)
    confidence_level: Mapped[str] = mapped_column(
        sa.String(32), default=ConfidenceLevel.LOW.value, nullable=False
    )
    urgency_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    urgency_level: Mapped[str] = mapped_column(
        sa.String(32), default=RiskUrgencyLevel.LOW.value, nullable=False
    )

    # Explainability & Traceability (JSON payloads)
    summary: Mapped[str] = mapped_column(sa.Text, nullable=False)
    limitations_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    contributing_signals: Mapped[list[dict[str, Any]]] = mapped_column(
        sa.JSON, default=list, nullable=False
    )
    mitigating_signals: Mapped[list[dict[str, Any]]] = mapped_column(
        sa.JSON, default=list, nullable=False
    )
    missing_information: Mapped[list[str]] = mapped_column(
        sa.JSON, default=list, nullable=False
    )
    calculation_trace: Mapped[dict[str, Any]] = mapped_column(
        sa.JSON, default=dict, nullable=False
    )

    # Synchronization & staleness tracking
    is_stale: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    stale_reason: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)

    # Controlled Analyst Override state (distinct from engine composite_score/risk_band)
    is_overridden: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    is_disputed: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    override_risk_band: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
    override_reason: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    override_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    override_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    assessed_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    override_by: Mapped["User | None"] = relationship("User", foreign_keys=[override_by_id])
    history_entries: Mapped[list["RiskAssessmentHistory"]] = relationship(
        "RiskAssessmentHistory",
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="desc(RiskAssessmentHistory.created_at)",
    )
    override_entries: Mapped[list["RiskOverride"]] = relationship(
        "RiskOverride",
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="desc(RiskOverride.created_at)",
    )


class RiskAssessmentHistory(Base):
    """Immutable historical record of risk score changes and reassessment triggers."""

    __tablename__ = "risk_assessment_history"
    __table_args__ = (
        sa.Index("ix_risk_history_assessment_created", "assessment_id", "created_at"),
        sa.Index("ix_risk_history_subject", "subject_type", "subject_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("risk_assessments.id", ondelete="CASCADE"), nullable=False
    )
    subject_type: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, nullable=False)

    engine_version: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    input_fingerprint: Mapped[str] = mapped_column(sa.String(64), nullable=False)

    composite_score: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    risk_band: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    urgency_level: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    confidence_score: Mapped[float] = mapped_column(sa.Float, nullable=False)

    previous_score: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    score_delta: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    trigger_reason: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    change_explanation: Mapped[str] = mapped_column(sa.Text, nullable=False)
    snapshot_metadata: Mapped[dict[str, Any]] = mapped_column(
        sa.JSON, default=dict, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    assessment: Mapped["RiskAssessment"] = relationship(
        "RiskAssessment", back_populates="history_entries"
    )


class RiskOverride(Base):
    """Immutable analyst override and restoration ledger."""

    __tablename__ = "risk_overrides"
    __table_args__ = (
        sa.Index("ix_risk_overrides_assessment_created", "assessment_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("risk_assessments.id", ondelete="CASCADE"), nullable=False
    )
    analyst_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    action: Mapped[str] = mapped_column(
        sa.String(32), default=RiskOverrideAction.OVERRIDE.value, nullable=False
    )
    original_score: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    original_band: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    override_band: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
    rationale: Mapped[str] = mapped_column(sa.Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    assessment: Mapped["RiskAssessment"] = relationship(
        "RiskAssessment", back_populates="override_entries"
    )
    analyst: Mapped["User | None"] = relationship("User", foreign_keys=[analyst_id])
