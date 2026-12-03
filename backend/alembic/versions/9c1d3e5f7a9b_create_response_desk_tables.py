"""create_response_desk_tables

Revision ID: 9c1d3e5f7a9b
Revises: 8b0c2d4e6f8a
Create Date: 2026-12-03 20:23:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "9c1d3e5f7a9b"
down_revision: Union[str, Sequence[str], None] = "8b0c2d4e6f8a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create Phase 10 Response Desk tables."""
    op.create_table(
        "response_playbooks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("steps", sa.JSON(), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", "version", name="uq_response_playbook_slug_version"),
    )
    op.create_index("ix_response_playbooks_cat_status", "response_playbooks", ["category", "status"], unique=False)

    op.create_table(
        "response_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_reference", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("priority", sa.String(length=32), nullable=False),
        sa.Column("priority_rationale", sa.Text(), nullable=False),
        sa.Column("assigned_analyst_id", sa.Uuid(), nullable=True),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("playbook_id", sa.Uuid(), nullable=True),
        sa.Column("playbook_version_snapshot", sa.JSON(), nullable=True),
        sa.Column("completed_playbook_steps", sa.JSON(), nullable=False),
        sa.Column("objectives", sa.JSON(), nullable=False),
        sa.Column("outcome_summary", sa.Text(), nullable=True),
        sa.Column("closure_rationale", sa.Text(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_by_id", sa.Uuid(), nullable=True),
        sa.Column("reopen_history", sa.JSON(), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_analyst_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["closed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["playbook_id"], ["response_playbooks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_response_cases_case_reference", "response_cases", ["case_reference"], unique=True)
    op.create_index("ix_response_cases_status_priority", "response_cases", ["status", "priority"], unique=False)
    op.create_index("ix_response_cases_assigned", "response_cases", ["assigned_analyst_id"], unique=False)
    op.create_index("ix_response_cases_org", "response_cases", ["organization_id"], unique=False)

    op.create_table(
        "response_case_incidents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("link_rationale", sa.Text(), nullable=False),
        sa.Column("linked_by_id", sa.Uuid(), nullable=True),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["response_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["incident_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["linked_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("case_id", "incident_id", name="uq_response_case_incident"),
    )
    op.create_index("ix_response_case_incidents_case_id", "response_case_incidents", ["case_id"], unique=False)
    op.create_index("ix_response_case_incidents_incident_id", "response_case_incidents", ["incident_id"], unique=False)

    op.create_table(
        "response_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("task_reference", sa.String(length=64), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("priority", sa.String(length=32), nullable=False),
        sa.Column("assigned_to_id", sa.Uuid(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False),
        sa.Column("playbook_step_key", sa.String(length=64), nullable=True),
        sa.Column("depends_on_task_id", sa.Uuid(), nullable=True),
        sa.Column("requires_approval", sa.Boolean(), nullable=False),
        sa.Column("requires_evidence", sa.Boolean(), nullable=False),
        sa.Column("completion_notes", sa.Text(), nullable=True),
        sa.Column("evidence_reference", sa.String(length=64), nullable=True),
        sa.Column("completed_by_id", sa.Uuid(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_to_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["case_id"], ["response_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["completed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["depends_on_task_id"], ["response_tasks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_reference"),
    )
    op.create_index("ix_response_tasks_case_status", "response_tasks", ["case_id", "status"], unique=False)
    op.create_index("ix_response_tasks_assigned", "response_tasks", ["assigned_to_id"], unique=False)

    op.create_table(
        "response_approvals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("approval_reference", sa.String(length=64), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=True),
        sa.Column("action_summary", sa.String(length=512), nullable=False),
        sa.Column("action_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("requested_by_id", sa.Uuid(), nullable=False),
        sa.Column("approver_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("request_rationale", sa.Text(), nullable=False),
        sa.Column("decision_rationale", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["approver_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["case_id"], ["response_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["response_tasks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("approval_reference"),
    )
    op.create_index("ix_response_approvals_case_status", "response_approvals", ["case_id", "status"], unique=False)

    op.create_table(
        "response_action_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("action_reference", sa.String(length=64), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=True),
        sa.Column("approval_id", sa.Uuid(), nullable=True),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("external_system", sa.String(length=128), nullable=False),
        sa.Column("execution_method", sa.String(length=64), nullable=False),
        sa.Column("executed_by_id", sa.Uuid(), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("external_reference_number", sa.String(length=128), nullable=True),
        sa.Column("outcome_notes", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("verified_by_id", sa.Uuid(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_notes", sa.Text(), nullable=True),
        sa.Column("evidence_reference", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approval_id"], ["response_approvals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["case_id"], ["response_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["executed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["task_id"], ["response_tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["verified_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("action_reference"),
    )
    op.create_index("ix_response_actions_case_verif", "response_action_records", ["case_id", "verification_status"], unique=False)

    op.create_table(
        "victim_guidance_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("template_version", sa.String(length=16), nullable=False),
        sa.Column("guidance_title", sa.String(length=255), nullable=False),
        sa.Column("guidance_steps", sa.JSON(), nullable=False),
        sa.Column("official_resources", sa.JSON(), nullable=False),
        sa.Column("custom_notes", sa.Text(), nullable=True),
        sa.Column("handoff_status", sa.String(length=32), nullable=False),
        sa.Column("prepared_by_id", sa.Uuid(), nullable=True),
        sa.Column("handed_off_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["response_cases.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["incident_id"], ["incident_reports.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["prepared_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_victim_guidance_records_case_id", "victim_guidance_records", ["case_id"], unique=False)

    op.create_table(
        "response_timeline_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["case_id"], ["response_cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_response_timeline_case_time", "response_timeline_events", ["case_id", "created_at"], unique=False)


def downgrade() -> None:
    """Drop Phase 10 Response Desk tables."""
    op.drop_index("ix_response_timeline_case_time", table_name="response_timeline_events")
    op.drop_table("response_timeline_events")
    op.drop_index("ix_victim_guidance_records_case_id", table_name="victim_guidance_records")
    op.drop_table("victim_guidance_records")
    op.drop_index("ix_response_actions_case_verif", table_name="response_action_records")
    op.drop_table("response_action_records")
    op.drop_index("ix_response_approvals_case_status", table_name="response_approvals")
    op.drop_table("response_approvals")
    op.drop_index("ix_response_tasks_assigned", table_name="response_tasks")
    op.drop_index("ix_response_tasks_case_status", table_name="response_tasks")
    op.drop_table("response_tasks")
    op.drop_index("ix_response_case_incidents_incident_id", table_name="response_case_incidents")
    op.drop_index("ix_response_case_incidents_case_id", table_name="response_case_incidents")
    op.drop_table("response_case_incidents")
    op.drop_index("ix_response_cases_org", table_name="response_cases")
    op.drop_index("ix_response_cases_assigned", table_name="response_cases")
    op.drop_index("ix_response_cases_status_priority", table_name="response_cases")
    op.drop_index("ix_response_cases_case_reference", table_name="response_cases")
    op.drop_table("response_cases")
    op.drop_index("ix_response_playbooks_cat_status", table_name="response_playbooks")
    op.drop_table("response_playbooks")
