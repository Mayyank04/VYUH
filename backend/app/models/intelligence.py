"""SQLAlchemy models for Phase 9 External Threat Intelligence, Cache, and Analyst Review."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import IntelPrivacyMode, IntelVerdict

if TYPE_CHECKING:
    from app.models.user import User


class IntelligenceProviderSetting(Base):
    """Stores local enable/disable state and operational telemetry for each provider (no secrets)."""

    __tablename__ = "intelligence_provider_settings"

    provider_id: Mapped[str] = mapped_column(sa.String(64), primary_key=True)
    is_enabled: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    last_status: Mapped[str] = mapped_column(sa.String(32), default="disabled", nullable=False)
    last_error: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class IntelligenceLookup(Base):
    """Explicit analyst-initiated external intelligence lookup with consent & review provenance."""

    __tablename__ = "intelligence_lookups"
    __table_args__ = (
        sa.Index("ix_intel_lookups_type_created", "indicator_type", "created_at"),
        sa.Index("ix_intel_lookups_analyst", "analyst_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    lookup_reference: Mapped[str] = mapped_column(
        sa.String(64), unique=True, index=True, nullable=False
    )
    analyst_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    indicator_type: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    canonical_indicator: Mapped[str] = mapped_column(sa.String(2048), nullable=False)
    defanged_indicator: Mapped[str] = mapped_column(sa.String(2048), nullable=False)
    was_sanitized: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    sanitization_notes: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    privacy_mode: Mapped[str] = mapped_column(
        sa.String(32), default=IntelPrivacyMode.MANUAL_LOOKUP.value, nullable=False
    )
    consent_confirmed: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)
    consent_timestamp: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    # Optional contextual associations
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("incident_reports.id", ondelete="SET NULL"), nullable=True, index=True
    )
    entity_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("graph_entities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    campaign_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Normalized summary & disagreement visibility
    summary_verdict: Mapped[str] = mapped_column(
        sa.String(32), default=IntelVerdict.UNKNOWN.value, nullable=False
    )
    has_disagreement: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    disagreement_explanation: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Separate Analyst Review Layer (never mutates provider results)
    review_action: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
    review_rationale: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    analyst: Mapped["User | None"] = relationship("User", foreign_keys=[analyst_id])
    reviewed_by: Mapped["User | None"] = relationship("User", foreign_keys=[reviewed_by_id])
    results: Mapped[list["IntelligenceResult"]] = relationship(
        "IntelligenceResult",
        back_populates="lookup",
        cascade="all, delete-orphan",
        order_by="asc(IntelligenceResult.provider_id)",
    )


class IntelligenceResult(Base):
    """Per-provider normalized external intelligence result."""

    __tablename__ = "intelligence_results"
    __table_args__ = (
        sa.Index("ix_intel_results_lookup_provider", "lookup_id", "provider_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    lookup_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("intelligence_lookups.id", ondelete="CASCADE"), nullable=False
    )

    provider_id: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    provider_name: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    provider_version: Mapped[str] = mapped_column(sa.String(32), nullable=False)

    verdict: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    provider_verdict_raw: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    confidence: Mapped[float] = mapped_column(sa.Float, default=0.0, nullable=False)
    threat_categories: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)
    tags: Mapped[list[str]] = mapped_column(sa.JSON, default=list, nullable=False)

    source_reference: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
    first_seen_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    report_count: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)

    cache_hit: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    data_freshness: Mapped[str] = mapped_column(sa.String(32), default="live", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    result_status: Mapped[str] = mapped_column(sa.String(32), default="success", nullable=False)
    error_message: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
    attribution: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)
    limitations: Mapped[str] = mapped_column(sa.Text, default="", nullable=False)
    raw_summary: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    lookup: Mapped["IntelligenceLookup"] = relationship("IntelligenceLookup", back_populates="results")


class IntelligenceCacheEntry(Base):
    """TTL-bounded local cache for normalized external intelligence responses."""

    __tablename__ = "intelligence_cache_entries"
    __table_args__ = (
        sa.UniqueConstraint(
            "provider_id", "indicator_type", "indicator_hash", name="uq_intel_cache_key"
        ),
        sa.Index("ix_intel_cache_expires", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    provider_id: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    indicator_type: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    indicator_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    defanged_indicator: Mapped[str] = mapped_column(sa.String(2048), nullable=False)

    cache_version: Mapped[str] = mapped_column(sa.String(16), default="v1", nullable=False)
    normalized_payload: Mapped[dict[str, Any]] = mapped_column(sa.JSON, nullable=False)
    cached_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
