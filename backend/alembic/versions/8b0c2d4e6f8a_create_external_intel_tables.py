"""create_external_intel_tables

Revision ID: 8b0c2d4e6f8a
Revises: 7a9b1c3d5e7f
Create Date: 2026-12-02 12:12:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8b0c2d4e6f8a"
down_revision: Union[str, Sequence[str], None] = "7a9b1c3d5e7f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create Phase 9 External Intelligence tables."""
    op.create_table(
        "intelligence_provider_settings",
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("last_status", sa.String(length=32), nullable=False),
        sa.Column("last_error", sa.String(length=255), nullable=True),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("provider_id"),
    )

    op.create_table(
        "intelligence_lookups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lookup_reference", sa.String(length=64), nullable=False),
        sa.Column("analyst_id", sa.Uuid(), nullable=True),
        sa.Column("indicator_type", sa.String(length=32), nullable=False),
        sa.Column("canonical_indicator", sa.String(length=2048), nullable=False),
        sa.Column("defanged_indicator", sa.String(length=2048), nullable=False),
        sa.Column("was_sanitized", sa.Boolean(), nullable=False),
        sa.Column("sanitization_notes", sa.JSON(), nullable=False),
        sa.Column("privacy_mode", sa.String(length=32), nullable=False),
        sa.Column("consent_confirmed", sa.Boolean(), nullable=False),
        sa.Column("consent_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=True),
        sa.Column("entity_id", sa.Uuid(), nullable=True),
        sa.Column("campaign_id", sa.Uuid(), nullable=True),
        sa.Column("summary_verdict", sa.String(length=32), nullable=False),
        sa.Column("has_disagreement", sa.Boolean(), nullable=False),
        sa.Column("disagreement_explanation", sa.Text(), nullable=True),
        sa.Column("review_action", sa.String(length=32), nullable=True),
        sa.Column("review_rationale", sa.Text(), nullable=True),
        sa.Column("reviewed_by_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["analyst_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["campaign_id"], ["campaigns.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["entity_id"], ["graph_entities.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["incident_id"], ["incident_reports.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_intel_lookups_lookup_reference", "intelligence_lookups", ["lookup_reference"], unique=True)
    op.create_index("ix_intel_lookups_type_created", "intelligence_lookups", ["indicator_type", "created_at"], unique=False)
    op.create_index("ix_intel_lookups_analyst", "intelligence_lookups", ["analyst_id", "created_at"], unique=False)
    op.create_index("ix_intel_lookups_incident_id", "intelligence_lookups", ["incident_id"], unique=False)
    op.create_index("ix_intel_lookups_entity_id", "intelligence_lookups", ["entity_id"], unique=False)
    op.create_index("ix_intel_lookups_campaign_id", "intelligence_lookups", ["campaign_id"], unique=False)

    op.create_table(
        "intelligence_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lookup_id", sa.Uuid(), nullable=False),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("provider_name", sa.String(length=128), nullable=False),
        sa.Column("provider_version", sa.String(length=32), nullable=False),
        sa.Column("verdict", sa.String(length=32), nullable=False),
        sa.Column("provider_verdict_raw", sa.String(length=255), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("threat_categories", sa.JSON(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("source_reference", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("report_count", sa.Integer(), nullable=True),
        sa.Column("cache_hit", sa.Boolean(), nullable=False),
        sa.Column("data_freshness", sa.String(length=32), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("result_status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.String(length=512), nullable=True),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.Column("raw_summary", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lookup_id"], ["intelligence_lookups.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_intel_results_lookup_provider", "intelligence_results", ["lookup_id", "provider_id"], unique=False)

    op.create_table(
        "intelligence_cache_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("indicator_type", sa.String(length=32), nullable=False),
        sa.Column("indicator_hash", sa.String(length=64), nullable=False),
        sa.Column("defanged_indicator", sa.String(length=2048), nullable=False),
        sa.Column("cache_version", sa.String(length=16), nullable=False),
        sa.Column("normalized_payload", sa.JSON(), nullable=False),
        sa.Column("cached_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_id", "indicator_type", "indicator_hash", name="uq_intel_cache_key"),
    )
    op.create_index("ix_intel_cache_expires", "intelligence_cache_entries", ["expires_at"], unique=False)


def downgrade() -> None:
    """Drop Phase 9 External Intelligence tables."""
    op.drop_index("ix_intel_cache_expires", table_name="intelligence_cache_entries")
    op.drop_table("intelligence_cache_entries")
    op.drop_index("ix_intel_results_lookup_provider", table_name="intelligence_results")
    op.drop_table("intelligence_results")
    op.drop_index("ix_intel_lookups_campaign_id", table_name="intelligence_lookups")
    op.drop_index("ix_intel_lookups_entity_id", table_name="intelligence_lookups")
    op.drop_index("ix_intel_lookups_incident_id", table_name="intelligence_lookups")
    op.drop_index("ix_intel_lookups_analyst", table_name="intelligence_lookups")
    op.drop_index("ix_intel_lookups_type_created", table_name="intelligence_lookups")
    op.drop_index("ix_intel_lookups_lookup_reference", table_name="intelligence_lookups")
    op.drop_table("intelligence_lookups")
    op.drop_table("intelligence_provider_settings")
