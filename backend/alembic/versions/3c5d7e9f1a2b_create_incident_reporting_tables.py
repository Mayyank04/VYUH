"""create_incident_reporting_tables

Revision ID: 3c5d7e9f1a2b
Revises: 2a4b6c8d0e1f
Create Date: 2026-11-30 19:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3c5d7e9f1a2b"
down_revision: str | Sequence[str] | None = "2a4b6c8d0e1f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema with Phase 4 Incident Reporting and Triage tables."""
    # 1. incident_reports
    op.create_table(
        "incident_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_reference", sa.String(length=32), nullable=False),
        sa.Column("reporter_user_id", sa.Uuid(), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("category_other_description", sa.String(length=255), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("incident_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("ongoing", sa.Boolean(), nullable=False),
        sa.Column("channel", sa.String(length=64), nullable=False),
        sa.Column("affected_service", sa.String(length=100), nullable=True),
        sa.Column("suspected_sender", sa.String(length=255), nullable=True),
        sa.Column("message_content", sa.Text(), nullable=True),
        sa.Column("target_url", sa.String(length=4096), nullable=True),
        sa.Column("financial_loss_occurred", sa.Boolean(), nullable=False),
        sa.Column("estimated_loss_amount", sa.Numeric(precision=12, scale=2, asdecimal=False), nullable=True),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("payment_method", sa.String(length=64), nullable=True),
        sa.Column("transaction_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("funds_recovered", sa.Boolean(), nullable=False),
        sa.Column("account_access_affected", sa.Boolean(), nullable=False),
        sa.Column("personal_data_exposed", sa.Boolean(), nullable=False),
        sa.Column("device_affected", sa.String(length=64), nullable=True),
        sa.Column("contact_email", sa.String(length=255), nullable=True),
        sa.Column("contact_phone", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("priority", sa.String(length=32), nullable=False),
        sa.Column("priority_reason", sa.String(length=255), nullable=True),
        sa.Column("assigned_analyst_id", sa.Uuid(), nullable=True),
        sa.Column("report_summary", sa.Text(), nullable=False),
        sa.Column("redaction_status", sa.String(length=32), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["assigned_analyst_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reporter_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_incident_reports_report_reference"), "incident_reports", ["report_reference"], unique=True)
    op.create_index(op.f("ix_incident_reports_reporter_user_id"), "incident_reports", ["reporter_user_id"], unique=False)
    op.create_index(op.f("ix_incident_reports_assigned_analyst_id"), "incident_reports", ["assigned_analyst_id"], unique=False)
    op.create_index(op.f("ix_incident_reports_category"), "incident_reports", ["category"], unique=False)
    op.create_index(op.f("ix_incident_reports_status"), "incident_reports", ["status"], unique=False)
    op.create_index(op.f("ix_incident_reports_priority"), "incident_reports", ["priority"], unique=False)
    op.create_index(op.f("ix_incident_reports_submitted_at"), "incident_reports", ["submitted_at"], unique=False)

    # 2. incident_report_indicators
    op.create_table(
        "incident_report_indicators",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("indicator_type", sa.String(length=32), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("normalized_value", sa.String(length=1024), nullable=False),
        sa.Column("defanged_value", sa.String(length=1024), nullable=False),
        sa.Column("source_field", sa.String(length=64), nullable=False),
        sa.Column("context_snippet", sa.String(length=255), nullable=True),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_incident_report_indicators_report_id"), "incident_report_indicators", ["report_id"], unique=False)
    op.create_index(op.f("ix_incident_report_indicators_indicator_type"), "incident_report_indicators", ["indicator_type"], unique=False)
    op.create_index(op.f("ix_incident_report_indicators_normalized_value"), "incident_report_indicators", ["normalized_value"], unique=False)

    # 3. incident_report_timeline
    op.create_table(
        "incident_report_timeline",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["report_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_incident_report_timeline_report_id"), "incident_report_timeline", ["report_id"], unique=False)

    # 4. incident_report_notes
    op.create_table(
        "incident_report_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=True),
        sa.Column("note_type", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["report_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_incident_report_notes_report_id"), "incident_report_notes", ["report_id"], unique=False)
    op.create_index(op.f("ix_incident_report_notes_author_id"), "incident_report_notes", ["author_id"], unique=False)

    # 5. incident_report_assignments
    op.create_table(
        "incident_report_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("analyst_id", sa.Uuid(), nullable=True),
        sa.Column("assigned_by_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["analyst_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["assigned_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["report_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_incident_report_assignments_report_id"), "incident_report_assignments", ["report_id"], unique=False)
    op.create_index(op.f("ix_incident_report_assignments_analyst_id"), "incident_report_assignments", ["analyst_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_incident_report_assignments_analyst_id"), table_name="incident_report_assignments")
    op.drop_index(op.f("ix_incident_report_assignments_report_id"), table_name="incident_report_assignments")
    op.drop_table("incident_report_assignments")

    op.drop_index(op.f("ix_incident_report_notes_author_id"), table_name="incident_report_notes")
    op.drop_index(op.f("ix_incident_report_notes_report_id"), table_name="incident_report_notes")
    op.drop_table("incident_report_notes")

    op.drop_index(op.f("ix_incident_report_timeline_report_id"), table_name="incident_report_timeline")
    op.drop_table("incident_report_timeline")

    op.drop_index(op.f("ix_incident_report_indicators_normalized_value"), table_name="incident_report_indicators")
    op.drop_index(op.f("ix_incident_report_indicators_indicator_type"), table_name="incident_report_indicators")
    op.drop_index(op.f("ix_incident_report_indicators_report_id"), table_name="incident_report_indicators")
    op.drop_table("incident_report_indicators")

    op.drop_index(op.f("ix_incident_reports_submitted_at"), table_name="incident_reports")
    op.drop_index(op.f("ix_incident_reports_priority"), table_name="incident_reports")
    op.drop_index(op.f("ix_incident_reports_status"), table_name="incident_reports")
    op.drop_index(op.f("ix_incident_reports_category"), table_name="incident_reports")
    op.drop_index(op.f("ix_incident_reports_assigned_analyst_id"), table_name="incident_reports")
    op.drop_index(op.f("ix_incident_reports_reporter_user_id"), table_name="incident_reports")
    op.drop_index(op.f("ix_incident_reports_report_reference"), table_name="incident_reports")
    op.drop_table("incident_reports")
