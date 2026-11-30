"""SQLAlchemy models for Phase 6 ThreatGraph: Entities, Observations, Relationships, and Resolution History."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    EntityStatus,
    EntityType,
    EntityVerificationStatus,
    GraphRelationshipType,
    ObservationSourceType,
    RelationshipOrigin,
    RelationshipReviewState,
)

if TYPE_CHECKING:
    from app.models.evidence import EvidenceItem
    from app.models.incident import IncidentReport
    from app.models.scan import Scan
    from app.models.user import User


class GraphEntity(Base):
    """Represents a canonical, normalized threat entity in the ThreatGraph."""

    __tablename__ = "graph_entities"
    __table_args__ = (
        sa.UniqueConstraint("entity_type", "normalized_key", name="uq_graph_entities_type_key"),
        sa.Index("ix_graph_entities_type_status", "entity_type", "status"),
        sa.Index("ix_graph_entities_first_last", "first_seen", "last_seen"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    entity_reference: Mapped[str] = mapped_column(
        sa.String(32), unique=True, index=True, nullable=False
    )
    entity_type: Mapped[str] = mapped_column(
        sa.String(32), default=EntityType.DOMAIN.value, index=True, nullable=False
    )
    canonical_value: Mapped[str] = mapped_column(sa.String(2048), index=True, nullable=False)
    safe_display_value: Mapped[str] = mapped_column(sa.String(1024), nullable=False)
    normalized_key: Mapped[str] = mapped_column(sa.String(1024), index=True, nullable=False)

    first_seen: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
        nullable=False,
    )
    last_seen: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
        nullable=False,
    )

    observation_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    report_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    scanner_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    evidence_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    status: Mapped[str] = mapped_column(
        sa.String(32), default=EntityStatus.ACTIVE.value, index=True, nullable=False
    )
    verification_status: Mapped[str] = mapped_column(
        sa.String(32),
        default=EntityVerificationStatus.UNVERIFIED.value,
        index=True,
        nullable=False,
    )
    risk_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    merged_into_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    analyst_notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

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
    observations: Mapped[list["EntityObservation"]] = relationship(
        "EntityObservation",
        back_populates="entity",
        cascade="all, delete-orphan",
        order_by="desc(EntityObservation.observation_time)",
    )
    outgoing_relationships: Mapped[list["GraphRelationship"]] = relationship(
        "GraphRelationship",
        foreign_keys="[GraphRelationship.source_entity_id]",
        back_populates="source_entity",
        cascade="all, delete-orphan",
    )
    incoming_relationships: Mapped[list["GraphRelationship"]] = relationship(
        "GraphRelationship",
        foreign_keys="[GraphRelationship.target_entity_id]",
        back_populates="target_entity",
        cascade="all, delete-orphan",
    )
    merged_into: Mapped["GraphEntity | None"] = relationship(
        "GraphEntity",
        remote_side=[id],
        foreign_keys=[merged_into_id],
    )


class EntityObservation(Base):
    """Represents an individual verifiable observation of an entity from a source."""

    __tablename__ = "entity_observations"
    __table_args__ = (
        sa.Index("ix_obs_source_type_record", "source_type", "source_record_id"),
        sa.Index("ix_obs_entity_time", "entity_id", "observation_time"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    entity_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="CASCADE"), nullable=False, index=True
    )

    source_type: Mapped[str] = mapped_column(
        sa.String(32), default=ObservationSourceType.INCIDENT_REPORT.value, index=True, nullable=False
    )
    source_record_id: Mapped[str] = mapped_column(sa.String(64), index=True, nullable=False)

    report_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("scans.id", ondelete="SET NULL"), nullable=True, index=True
    )
    evidence_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("evidence_items.id", ondelete="SET NULL"), nullable=True, index=True
    )

    source_field: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    extracted_context: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
    extraction_method: Mapped[str] = mapped_column(sa.String(64), default="deterministic", nullable=False)
    extraction_confidence: Mapped[str] = mapped_column(sa.String(32), default="medium", nullable=False)
    confidence_explanation: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    observation_time: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
        nullable=False,
    )
    analyst_review_status: Mapped[str] = mapped_column(sa.String(32), default="unreviewed", nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    entity: Mapped["GraphEntity"] = relationship("GraphEntity", back_populates="observations")
    report: Mapped["IncidentReport | None"] = relationship("IncidentReport")
    scan: Mapped["Scan | None"] = relationship("Scan")
    evidence: Mapped["EvidenceItem | None"] = relationship("EvidenceItem")


class GraphRelationship(Base):
    """Represents a directed or bidirectional edge between two entities in ThreatGraph."""

    __tablename__ = "graph_relationships"
    __table_args__ = (
        sa.Index("ix_rel_source_target_type", "source_entity_id", "target_entity_id", "relationship_type"),
        sa.Index("ix_rel_target_source", "target_entity_id", "source_entity_id"),
        sa.Index("ix_rel_dismissed", "is_dismissed"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    relationship_reference: Mapped[str] = mapped_column(
        sa.String(32), unique=True, index=True, nullable=False
    )

    source_entity_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_entity_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="CASCADE"), nullable=False, index=True
    )

    relationship_type: Mapped[str] = mapped_column(
        sa.String(64), default=GraphRelationshipType.CO_OCCURS_IN_REPORT.value, index=True, nullable=False
    )
    directionality: Mapped[str] = mapped_column(sa.String(32), default="directed", nullable=False)

    confidence: Mapped[str] = mapped_column(sa.String(32), default="medium", nullable=False)
    confidence_explanation: Mapped[str] = mapped_column(sa.Text, nullable=False)
    relationship_origin: Mapped[str] = mapped_column(
        sa.String(64), default=RelationshipOrigin.DETERMINISTIC_EXTRACTION.value, nullable=False
    )

    source_observation_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    related_report_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    related_evidence_ids: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    first_observed: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    last_observed: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    analyst_reviewed_state: Mapped[str] = mapped_column(
        sa.String(32), default=RelationshipReviewState.UNREVIEWED.value, index=True, nullable=False
    )
    analyst_rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    is_dismissed: Mapped[bool] = mapped_column(sa.Boolean, default=False, index=True, nullable=False)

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
    source_entity: Mapped["GraphEntity"] = relationship(
        "GraphEntity",
        foreign_keys=[source_entity_id],
        back_populates="outgoing_relationships",
    )
    target_entity: Mapped["GraphEntity"] = relationship(
        "GraphEntity",
        foreign_keys=[target_entity_id],
        back_populates="incoming_relationships",
    )
    created_by: Mapped["User | None"] = relationship("User")


class EntityMergeHistory(Base):
    """Auditable log of analyst-directed entity resolution merges for accountability and rollback."""

    __tablename__ = "entity_merge_history"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    merged_entity_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, nullable=False, index=True)
    target_entity_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    performed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    rationale: Mapped[str] = mapped_column(sa.Text, nullable=False)
    previous_state_json: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    target_entity: Mapped["GraphEntity"] = relationship("GraphEntity")
    performed_by: Mapped["User | None"] = relationship("User")
