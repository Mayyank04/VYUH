"""create_campaign_tables

Revision ID: 6f8a0b2c4d6e
Revises: 5e7f9a1b3c5d
Create Date: 2026-11-30 22:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "6f8a0b2c4d6e"
down_revision: str | Sequence[str] | None = "5e7f9a1b3c5d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema with Phase 7 Campaign Analysis tables."""
    # 1. campaign_detection_runs
    op.create_table(
        "campaign_detection_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_reference", sa.String(length=64), nullable=False),
        sa.Column("algorithm_version", sa.String(length=32), nullable=False, server_default="v1.0.0"),
        sa.Column("run_mode", sa.String(length=32), nullable=False, server_default="full_reconcile"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("incidents_evaluated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("entities_evaluated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("candidates_generated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("candidates_updated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("groups_rejected_by_rules", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("initiated_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["initiated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_det_runs_run_reference", "campaign_detection_runs", ["run_reference"], unique=True)
    op.create_index("ix_det_runs_status", "campaign_detection_runs", ["status"])
    op.create_index("ix_det_runs_started", "campaign_detection_runs", ["started_at"])

    # 2. campaigns
    op.create_table(
        "campaigns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("campaign_reference", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="candidate"),
        sa.Column("detection_source", sa.String(length=64), nullable=False, server_default="automated_detection"),
        sa.Column("detection_algorithm_version", sa.String(length=32), nullable=False, server_default="v1.0.0"),
        sa.Column("detection_run_id", sa.Uuid(), nullable=True),
        sa.Column("primary_signal_type", sa.String(length=64), nullable=False),
        sa.Column("confidence_level", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("incident_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("entity_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("relationship_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_by_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("analyst_rationale", sa.Text(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("dedup_signature", sa.String(length=128), nullable=False),
        sa.Column("is_monitored", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["detection_run_id"], ["campaign_detection_runs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_campaigns_reference", "campaigns", ["campaign_reference"], unique=True)
    op.create_index("ix_campaigns_status", "campaigns", ["status"])
    op.create_index("ix_campaigns_dedup", "campaigns", ["dedup_signature"])
    op.create_index("ix_campaigns_dates", "campaigns", ["first_observed_at", "last_observed_at"])
    op.create_index("ix_campaigns_primary_signal", "campaigns", ["primary_signal_type"])

    # 3. campaign_incident_memberships
    op.create_table(
        "campaign_incident_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("campaign_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("membership_status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("membership_type", sa.String(length=32), nullable=False, server_default="automated_detection"),
        sa.Column("inclusion_reason", sa.Text(), nullable=False),
        sa.Column("supporting_entity_ids", sa.JSON(), nullable=False),
        sa.Column("supporting_relationship_ids", sa.JSON(), nullable=False),
        sa.Column("detection_run_id", sa.Uuid(), nullable=True),
        sa.Column("added_by_id", sa.Uuid(), nullable=True),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("analyst_rationale", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["campaign_id"], ["campaigns.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["incident_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["detection_run_id"], ["campaign_detection_runs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["added_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("campaign_id", "incident_id", name="uq_campaign_incident"),
    )
    op.create_index("ix_camp_inc_status", "campaign_incident_memberships", ["campaign_id", "membership_status"])
    op.create_index("ix_camp_inc_incident", "campaign_incident_memberships", ["incident_id"])

    # 4. campaign_entity_memberships
    op.create_table(
        "campaign_entity_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("campaign_id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("entity_role", sa.String(length=32), nullable=False, server_default="supporting_infrastructure"),
        sa.Column("is_primary_pivot", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_generic_infrastructure", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("membership_type", sa.String(length=32), nullable=False, server_default="automated_detection"),
        sa.Column("inclusion_reason", sa.Text(), nullable=False),
        sa.Column("supporting_incident_ids", sa.JSON(), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["campaign_id"], ["campaigns.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["entity_id"], ["graph_entities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("campaign_id", "entity_id", name="uq_campaign_entity"),
    )
    op.create_index("ix_camp_ent_role", "campaign_entity_memberships", ["campaign_id", "entity_role"])
    op.create_index("ix_camp_ent_entity", "campaign_entity_memberships", ["entity_id"])

    # 5. campaign_candidate_explanations
    op.create_table(
        "campaign_candidate_explanations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("campaign_id", sa.Uuid(), nullable=False),
        sa.Column("explanation_type", sa.String(length=64), nullable=False),
        sa.Column("signal_strength", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("signal_specificity", sa.String(length=32), nullable=False, server_default="high"),
        sa.Column("explanation_text", sa.Text(), nullable=False),
        sa.Column("supporting_entity_ids", sa.JSON(), nullable=False),
        sa.Column("supporting_incident_ids", sa.JSON(), nullable=False),
        sa.Column("supporting_relationship_ids", sa.JSON(), nullable=False),
        sa.Column("rule_identifier", sa.String(length=64), nullable=False),
        sa.Column("rule_version", sa.String(length=32), nullable=False, server_default="v1.0.0"),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["campaign_id"], ["campaigns.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_camp_exp_camp_type", "campaign_candidate_explanations", ["campaign_id", "explanation_type"])


def downgrade() -> None:
    """Downgrade database schema by removing Phase 7 Campaign Analysis tables."""
    op.drop_table("campaign_candidate_explanations")
    op.drop_table("campaign_entity_memberships")
    op.drop_table("campaign_incident_memberships")
    op.drop_table("campaigns")
    op.drop_table("campaign_detection_runs")
