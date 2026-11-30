"""SQLAlchemy models for Phase 7: Campaign Candidates, Clustered Threat Analysis, Explanations, and Detection Runs."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    CampaignDetectionSource,
    CampaignEntityRole,
    CampaignMembershipStatus,
    CampaignMembershipType,
    CampaignStatus,
    DetectionRunMode,
    DetectionRunStatus,
    SignalSpecificity,
)

if TYPE_CHECKING:
    from app.models.incident import IncidentReport
    from app.models.threatgraph import GraphEntity
    from app.models.user import User


class Campaign(Base):
    """Represents an explainable campaign candidate or analyst-confirmed cluster in VYUH."""

    __tablename__ = "campaigns"
    __table_args__ = (
        sa.Index("ix_campaigns_status", "status"),
        sa.Index("ix_campaigns_dedup", "dedup_signature"),
        sa.Index("ix_campaigns_dates", "first_observed_at", "last_observed_at"),
        sa.Index("ix_campaigns_primary_signal", "primary_signal_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    campaign_reference: Mapped[str] = mapped_column(
        sa.String(64), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)

    status: Mapped[str] = mapped_column(
        sa.String(32), default=CampaignStatus.CANDIDATE.value, nullable=False
    )
    detection_source: Mapped[str] = mapped_column(
        sa.String(64), default=CampaignDetectionSource.AUTOMATED_DETECTION.value, nullable=False
    )
    detection_algorithm_version: Mapped[str] = mapped_column(
        sa.String(32), default="v1.0.0", nullable=False
    )
    detection_run_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("campaign_detection_runs.id", ondelete="SET NULL"), nullable=True, index=True
    )

    primary_signal_type: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    confidence_level: Mapped[str] = mapped_column(sa.String(32), default="medium", nullable=False)

    incident_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    entity_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    relationship_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    first_observed_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    last_observed_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    analyst_rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    dedup_signature: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    is_monitored: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    is_archived: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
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
    incident_memberships: Mapped[list["CampaignIncidentMembership"]] = relationship(
        "CampaignIncidentMembership",
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="desc(CampaignIncidentMembership.added_at)",
    )
    entity_memberships: Mapped[list["CampaignEntityMembership"]] = relationship(
        "CampaignEntityMembership",
        back_populates="campaign",
        cascade="all, delete-orphan",
    )
    explanations: Mapped[list["CampaignCandidateExplanation"]] = relationship(
        "CampaignCandidateExplanation",
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="asc(CampaignCandidateExplanation.created_at)",
    )
    detection_run: Mapped["CampaignDetectionRun | None"] = relationship(
        "CampaignDetectionRun",
        foreign_keys=[detection_run_id],
    )
    reviewed_by: Mapped["User | None"] = relationship("User", foreign_keys=[reviewed_by_id])


class CampaignIncidentMembership(Base):
    """Associates an IncidentReport with a Campaign cluster."""

    __tablename__ = "campaign_incident_memberships"
    __table_args__ = (
        sa.UniqueConstraint("campaign_id", "incident_id", name="uq_campaign_incident"),
        sa.Index("ix_camp_inc_status", "campaign_id", "membership_status"),
        sa.Index("ix_camp_inc_incident", "incident_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False
    )
    incident_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="CASCADE"), nullable=False
    )

    membership_status: Mapped[str] = mapped_column(
        sa.String(32), default=CampaignMembershipStatus.ACTIVE.value, nullable=False
    )
    membership_type: Mapped[str] = mapped_column(
        sa.String(32), default=CampaignMembershipType.AUTOMATED_DETECTION.value, nullable=False
    )
    inclusion_reason: Mapped[str] = mapped_column(sa.Text, nullable=False)

    supporting_entity_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    supporting_relationship_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    detection_run_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("campaign_detection_runs.id", ondelete="SET NULL"), nullable=True
    )
    added_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    added_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    removed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    analyst_rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="incident_memberships")
    incident: Mapped["IncidentReport"] = relationship("IncidentReport")


class CampaignEntityMembership(Base):
    """Associates a GraphEntity with a Campaign cluster."""

    __tablename__ = "campaign_entity_memberships"
    __table_args__ = (
        sa.UniqueConstraint("campaign_id", "entity_id", name="uq_campaign_entity"),
        sa.Index("ix_camp_ent_role", "campaign_id", "entity_role"),
        sa.Index("ix_camp_ent_entity", "entity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="CASCADE"), nullable=False
    )

    entity_role: Mapped[str] = mapped_column(
        sa.String(32), default=CampaignEntityRole.SUPPORTING_INFRASTRUCTURE.value, nullable=False
    )
    is_primary_pivot: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    is_generic_infrastructure: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    membership_type: Mapped[str] = mapped_column(
        sa.String(32), default=CampaignMembershipType.AUTOMATED_DETECTION.value, nullable=False
    )
    inclusion_reason: Mapped[str] = mapped_column(sa.Text, nullable=False)
    supporting_incident_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    added_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="entity_memberships")
    entity: Mapped["GraphEntity"] = relationship("GraphEntity")


class CampaignCandidateExplanation(Base):
    """Stores structured, explainable findings and limitations for a Campaign Candidate."""

    __tablename__ = "campaign_candidate_explanations"
    __table_args__ = (
        sa.Index("ix_camp_exp_camp_type", "campaign_id", "explanation_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )

    explanation_type: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    signal_strength: Mapped[str] = mapped_column(sa.String(32), default="medium", nullable=False)
    signal_specificity: Mapped[str] = mapped_column(
        sa.String(32), default=SignalSpecificity.HIGH.value, nullable=False
    )

    explanation_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    supporting_entity_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    supporting_incident_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    supporting_relationship_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    rule_identifier: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    rule_version: Mapped[str] = mapped_column(sa.String(32), default="v1.0.0", nullable=False)
    limitations: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="explanations")


class CampaignDetectionRun(Base):
    """Auditable log of a campaign candidate detection or reconciliation execution."""

    __tablename__ = "campaign_detection_runs"
    __table_args__ = (
        sa.Index("ix_det_runs_status", "status"),
        sa.Index("ix_det_runs_started", "started_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    run_reference: Mapped[str] = mapped_column(
        sa.String(64), unique=True, nullable=False
    )
    algorithm_version: Mapped[str] = mapped_column(sa.String(32), default="v1.0.0", nullable=False)
    run_mode: Mapped[str] = mapped_column(
        sa.String(32), default=DetectionRunMode.FULL_RECONCILE.value, nullable=False
    )
    status: Mapped[str] = mapped_column(
        sa.String(32), default=DetectionRunStatus.PENDING.value, nullable=False
    )

    configuration: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(sa.Float, nullable=True)

    incidents_evaluated: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    entities_evaluated: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    candidates_generated: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    candidates_updated: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    groups_rejected_by_rules: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    error_summary: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    initiated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    initiated_by: Mapped["User | None"] = relationship("User")
