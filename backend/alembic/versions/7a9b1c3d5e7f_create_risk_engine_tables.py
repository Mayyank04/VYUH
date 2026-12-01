"""create_risk_engine_tables

Revision ID: 7a9b1c3d5e7f
Revises: 6f8a0b2c4d6e
Create Date: 2026-12-01 10:52:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7a9b1c3d5e7f"
down_revision: Union[str, Sequence[str], None] = "6f8a0b2c4d6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create Phase 8 Risk Engine tables: risk_assessments, risk_assessment_history, risk_overrides."""
    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assessment_reference", sa.String(length=64), nullable=False),
        sa.Column("subject_type", sa.String(length=32), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("subject_reference", sa.String(length=64), nullable=False),
        sa.Column("engine_version", sa.String(length=32), nullable=False),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("threat_severity_score", sa.Integer(), nullable=False),
        sa.Column("exposure_score", sa.Integer(), nullable=False),
        sa.Column("impact_score", sa.Integer(), nullable=False),
        sa.Column("corroboration_score", sa.Integer(), nullable=False),
        sa.Column("composite_score", sa.Integer(), nullable=False),
        sa.Column("risk_band", sa.String(length=32), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("confidence_level", sa.String(length=32), nullable=False),
        sa.Column("urgency_score", sa.Integer(), nullable=False),
        sa.Column("urgency_level", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("limitations_text", sa.Text(), nullable=False),
        sa.Column("contributing_signals", sa.JSON(), nullable=False),
        sa.Column("mitigating_signals", sa.JSON(), nullable=False),
        sa.Column("missing_information", sa.JSON(), nullable=False),
        sa.Column("calculation_trace", sa.JSON(), nullable=False),
        sa.Column("is_stale", sa.Boolean(), nullable=False),
        sa.Column("stale_reason", sa.String(length=255), nullable=True),
        sa.Column("is_overridden", sa.Boolean(), nullable=False),
        sa.Column("is_disputed", sa.Boolean(), nullable=False),
        sa.Column("override_risk_band", sa.String(length=32), nullable=True),
        sa.Column("override_reason", sa.Text(), nullable=True),
        sa.Column("override_by_id", sa.Uuid(), nullable=True),
        sa.Column("override_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["override_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subject_type", "subject_id", name="uq_risk_assessments_subject"),
    )
    op.create_index(
        "ix_risk_assessments_assessment_reference",
        "risk_assessments",
        ["assessment_reference"],
        unique=True,
    )
    op.create_index(
        "ix_risk_assessments_band_score",
        "risk_assessments",
        ["risk_band", "composite_score"],
        unique=False,
    )
    op.create_index(
        "ix_risk_assessments_urgency",
        "risk_assessments",
        ["urgency_level", "urgency_score"],
        unique=False,
    )
    op.create_index(
        "ix_risk_assessments_stale",
        "risk_assessments",
        ["is_stale"],
        unique=False,
    )
    op.create_index(
        "ix_risk_assessments_assessed_at",
        "risk_assessments",
        ["assessed_at"],
        unique=False,
    )

    op.create_table(
        "risk_assessment_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assessment_id", sa.Uuid(), nullable=False),
        sa.Column("subject_type", sa.String(length=32), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("engine_version", sa.String(length=32), nullable=False),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("composite_score", sa.Integer(), nullable=False),
        sa.Column("risk_band", sa.String(length=32), nullable=False),
        sa.Column("urgency_level", sa.String(length=32), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("previous_score", sa.Integer(), nullable=True),
        sa.Column("score_delta", sa.Integer(), nullable=False),
        sa.Column("trigger_reason", sa.String(length=100), nullable=False),
        sa.Column("change_explanation", sa.Text(), nullable=False),
        sa.Column("snapshot_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assessment_id"], ["risk_assessments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_risk_history_assessment_created",
        "risk_assessment_history",
        ["assessment_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_risk_history_subject",
        "risk_assessment_history",
        ["subject_type", "subject_id"],
        unique=False,
    )

    op.create_table(
        "risk_overrides",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assessment_id", sa.Uuid(), nullable=False),
        sa.Column("analyst_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("original_score", sa.Integer(), nullable=False),
        sa.Column("original_band", sa.String(length=32), nullable=False),
        sa.Column("override_band", sa.String(length=32), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["analyst_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["assessment_id"], ["risk_assessments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_risk_overrides_assessment_created",
        "risk_overrides",
        ["assessment_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    """Drop Phase 8 Risk Engine tables cleanly."""
    op.drop_index("ix_risk_overrides_assessment_created", table_name="risk_overrides")
    op.drop_table("risk_overrides")
    op.drop_index("ix_risk_history_subject", table_name="risk_assessment_history")
    op.drop_index("ix_risk_history_assessment_created", table_name="risk_assessment_history")
    op.drop_table("risk_assessment_history")
    op.drop_index("ix_risk_assessments_assessed_at", table_name="risk_assessments")
    op.drop_index("ix_risk_assessments_stale", table_name="risk_assessments")
    op.drop_index("ix_risk_assessments_urgency", table_name="risk_assessments")
    op.drop_index("ix_risk_assessments_band_score", table_name="risk_assessments")
    op.drop_index("ix_risk_assessments_assessment_reference", table_name="risk_assessments")
    op.drop_table("risk_assessments")
