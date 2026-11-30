"""create_threatgraph_tables

Revision ID: 5e7f9a1b3c5d
Revises: 4d6e8f0a2b3c
Create Date: 2026-11-30 21:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5e7f9a1b3c5d"
down_revision: str | Sequence[str] | None = "4d6e8f0a2b3c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema with Phase 6 ThreatGraph tables."""
    # 1. graph_entities
    op.create_table(
        "graph_entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_reference", sa.String(length=32), nullable=False),
        sa.Column("entity_type", sa.String(length=32), nullable=False),
        sa.Column("canonical_value", sa.String(length=2048), nullable=False),
        sa.Column("safe_display_value", sa.String(length=1024), nullable=False),
        sa.Column("normalized_key", sa.String(length=1024), nullable=False),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observation_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("report_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("scanner_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("evidence_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="unverified"),
        sa.Column("risk_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("merged_into_id", sa.Uuid(), nullable=True),
        sa.Column("analyst_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["merged_into_id"], ["graph_entities.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_type", "normalized_key", name="uq_graph_entities_type_key"),
    )
    op.create_index("ix_graph_entities_entity_reference", "graph_entities", ["entity_reference"], unique=True)
    op.create_index("ix_graph_entities_entity_type", "graph_entities", ["entity_type"])
    op.create_index("ix_graph_entities_canonical_value", "graph_entities", ["canonical_value"])
    op.create_index("ix_graph_entities_normalized_key", "graph_entities", ["normalized_key"])
    op.create_index("ix_graph_entities_first_seen", "graph_entities", ["first_seen"])
    op.create_index("ix_graph_entities_last_seen", "graph_entities", ["last_seen"])
    op.create_index("ix_graph_entities_status", "graph_entities", ["status"])
    op.create_index("ix_graph_entities_verification_status", "graph_entities", ["verification_status"])
    op.create_index("ix_graph_entities_merged_into_id", "graph_entities", ["merged_into_id"])
    op.create_index("ix_graph_entities_type_status", "graph_entities", ["entity_type", "status"])
    op.create_index("ix_graph_entities_first_last", "graph_entities", ["first_seen", "last_seen"])

    # 2. entity_observations
    op.create_table(
        "entity_observations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_record_id", sa.String(length=64), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=True),
        sa.Column("scan_id", sa.Uuid(), nullable=True),
        sa.Column("evidence_id", sa.Uuid(), nullable=True),
        sa.Column("source_field", sa.String(length=64), nullable=False),
        sa.Column("extracted_context", sa.String(length=512), nullable=True),
        sa.Column("extraction_method", sa.String(length=64), nullable=False, server_default="deterministic"),
        sa.Column("extraction_confidence", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("confidence_explanation", sa.Text(), nullable=True),
        sa.Column("observation_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("analyst_review_status", sa.String(length=32), nullable=False, server_default="unreviewed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["entity_id"], ["graph_entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["report_id"], ["incident_reports.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence_items.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_observations_entity_id", "entity_observations", ["entity_id"])
    op.create_index("ix_entity_observations_source_type", "entity_observations", ["source_type"])
    op.create_index("ix_entity_observations_source_record_id", "entity_observations", ["source_record_id"])
    op.create_index("ix_entity_observations_report_id", "entity_observations", ["report_id"])
    op.create_index("ix_entity_observations_scan_id", "entity_observations", ["scan_id"])
    op.create_index("ix_entity_observations_evidence_id", "entity_observations", ["evidence_id"])
    op.create_index("ix_entity_observations_observation_time", "entity_observations", ["observation_time"])
    op.create_index("ix_obs_source_type_record", "entity_observations", ["source_type", "source_record_id"])
    op.create_index("ix_obs_entity_time", "entity_observations", ["entity_id", "observation_time"])

    # 3. graph_relationships
    op.create_table(
        "graph_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("relationship_reference", sa.String(length=32), nullable=False),
        sa.Column("source_entity_id", sa.Uuid(), nullable=False),
        sa.Column("target_entity_id", sa.Uuid(), nullable=False),
        sa.Column("relationship_type", sa.String(length=64), nullable=False),
        sa.Column("directionality", sa.String(length=32), nullable=False, server_default="directed"),
        sa.Column("confidence", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("confidence_explanation", sa.Text(), nullable=False),
        sa.Column("relationship_origin", sa.String(length=64), nullable=False),
        sa.Column("source_observation_ids", sa.JSON(), nullable=False),
        sa.Column("related_report_ids", sa.JSON(), nullable=False),
        sa.Column("related_evidence_ids", sa.JSON(), nullable=False),
        sa.Column("first_observed", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_observed", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("analyst_reviewed_state", sa.String(length=32), nullable=False, server_default="unreviewed"),
        sa.Column("analyst_rationale", sa.Text(), nullable=True),
        sa.Column("is_dismissed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["source_entity_id"], ["graph_entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_entity_id"], ["graph_entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_graph_relationships_relationship_reference", "graph_relationships", ["relationship_reference"], unique=True)
    op.create_index("ix_graph_relationships_source_entity_id", "graph_relationships", ["source_entity_id"])
    op.create_index("ix_graph_relationships_target_entity_id", "graph_relationships", ["target_entity_id"])
    op.create_index("ix_graph_relationships_relationship_type", "graph_relationships", ["relationship_type"])
    op.create_index("ix_graph_relationships_analyst_reviewed_state", "graph_relationships", ["analyst_reviewed_state"])
    op.create_index("ix_graph_relationships_is_dismissed", "graph_relationships", ["is_dismissed"])
    op.create_index("ix_rel_source_target_type", "graph_relationships", ["source_entity_id", "target_entity_id", "relationship_type"])
    op.create_index("ix_rel_target_source", "graph_relationships", ["target_entity_id", "source_entity_id"])
    op.create_index("ix_rel_dismissed", "graph_relationships", ["is_dismissed"])

    # 4. entity_merge_history
    op.create_table(
        "entity_merge_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("merged_entity_id", sa.Uuid(), nullable=False),
        sa.Column("target_entity_id", sa.Uuid(), nullable=False),
        sa.Column("performed_by_id", sa.Uuid(), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("previous_state_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["target_entity_id"], ["graph_entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["performed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_merge_history_merged_entity_id", "entity_merge_history", ["merged_entity_id"])
    op.create_index("ix_entity_merge_history_target_entity_id", "entity_merge_history", ["target_entity_id"])
    op.create_index("ix_entity_merge_history_performed_by_id", "entity_merge_history", ["performed_by_id"])


def downgrade() -> None:
    """Downgrade database schema removing Phase 6 ThreatGraph tables."""
    op.drop_table("entity_merge_history")
    op.drop_table("graph_relationships")
    op.drop_table("entity_observations")
    op.drop_table("graph_entities")
