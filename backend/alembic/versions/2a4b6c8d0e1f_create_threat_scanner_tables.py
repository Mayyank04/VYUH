"""create_threat_scanner_tables

Revision ID: 2a4b6c8d0e1f
Revises: 1528448fc1c4
Create Date: 2026-11-30 19:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2a4b6c8d0e1f"
down_revision: str | Sequence[str] | None = "1528448fc1c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema with Threat Scanner tables."""
    # 1. scans table
    op.create_table(
        "scans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("scan_type", sa.String(length=32), nullable=False),
        sa.Column("raw_input", sa.Text(), nullable=False),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("risk_level", sa.String(length=32), nullable=False),
        sa.Column("verdict", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.Column("scan_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scans_user_id"), "scans", ["user_id"], unique=False)
    op.create_index(op.f("ix_scans_scan_type"), "scans", ["scan_type"], unique=False)
    op.create_index(op.f("ix_scans_input_hash"), "scans", ["input_hash"], unique=False)
    op.create_index(op.f("ix_scans_risk_level"), "scans", ["risk_level"], unique=False)
    op.create_index(op.f("ix_scans_created_at"), "scans", ["created_at"], unique=False)

    # 2. scan_findings table
    op.create_table(
        "scan_findings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scan_id", sa.Uuid(), nullable=False),
        sa.Column("rule_id", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("score_contribution", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scan_findings_scan_id"), "scan_findings", ["scan_id"], unique=False)
    op.create_index(op.f("ix_scan_findings_rule_id"), "scan_findings", ["rule_id"], unique=False)
    op.create_index(op.f("ix_scan_findings_severity"), "scan_findings", ["severity"], unique=False)

    # 3. scan_indicators table
    op.create_table(
        "scan_indicators",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scan_id", sa.Uuid(), nullable=False),
        sa.Column("indicator_type", sa.String(length=32), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("normalized_value", sa.String(length=1024), nullable=False),
        sa.Column("defanged_value", sa.String(length=1024), nullable=False),
        sa.Column("context", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scan_indicators_scan_id"), "scan_indicators", ["scan_id"], unique=False)
    op.create_index(op.f("ix_scan_indicators_indicator_type"), "scan_indicators", ["indicator_type"], unique=False)
    op.create_index(op.f("ix_scan_indicators_normalized_value"), "scan_indicators", ["normalized_value"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_scan_indicators_normalized_value"), table_name="scan_indicators")
    op.drop_index(op.f("ix_scan_indicators_indicator_type"), table_name="scan_indicators")
    op.drop_index(op.f("ix_scan_indicators_scan_id"), table_name="scan_indicators")
    op.drop_table("scan_indicators")

    op.drop_index(op.f("ix_scan_findings_severity"), table_name="scan_findings")
    op.drop_index(op.f("ix_scan_findings_rule_id"), table_name="scan_findings")
    op.drop_index(op.f("ix_scan_findings_scan_id"), table_name="scan_findings")
    op.drop_table("scan_findings")

    op.drop_index(op.f("ix_scans_created_at"), table_name="scans")
    op.drop_index(op.f("ix_scans_risk_level"), table_name="scans")
    op.drop_index(op.f("ix_scans_input_hash"), table_name="scans")
    op.drop_index(op.f("ix_scans_scan_type"), table_name="scans")
    op.drop_index(op.f("ix_scans_user_id"), table_name="scans")
    op.drop_table("scans")
