"""create_evidence_vault_tables

Revision ID: 4d6e8f0a2b3c
Revises: 3c5d7e9f1a2b
Create Date: 2026-11-30 20:15:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4d6e8f0a2b3c"
down_revision: str | Sequence[str] | None = "3c5d7e9f1a2b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema with Phase 5 Secure Evidence Vault & Custody tables."""
    # 1. evidence_items
    op.create_table(
        "evidence_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("evidence_reference", sa.String(length=32), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("uploader_id", sa.Uuid(), nullable=True),
        sa.Column("uploader_role", sa.String(length=32), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_extension", sa.String(length=16), nullable=False),
        sa.Column("detected_mime_type", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_path", sa.String(length=512), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("is_encrypted", sa.Boolean(), nullable=False),
        sa.Column("encryption_algorithm", sa.String(length=32), nullable=False),
        sa.Column("evidence_category", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_description", sa.Text(), nullable=True),
        sa.Column("collection_method", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("integrity_status", sa.String(length=32), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("redaction_state", sa.String(length=32), nullable=False),
        sa.Column("flagged", sa.Boolean(), nullable=False),
        sa.Column("flag_reason", sa.String(length=255), nullable=True),
        sa.Column("deletion_requested", sa.Boolean(), nullable=False),
        sa.Column("deletion_request_reason", sa.Text(), nullable=True),
        sa.Column("deletion_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["incident_id"], ["incident_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploader_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_items_created_at", "evidence_items", ["created_at"], unique=False)
    op.create_index(
        "ix_evidence_items_evidence_category", "evidence_items", ["evidence_category"], unique=False
    )
    op.create_index(
        "ix_evidence_items_evidence_reference", "evidence_items", ["evidence_reference"], unique=True
    )
    op.create_index("ix_evidence_items_incident_id", "evidence_items", ["incident_id"], unique=False)
    op.create_index(
        "ix_evidence_items_integrity_status", "evidence_items", ["integrity_status"], unique=False
    )
    op.create_index("ix_evidence_items_sha256_hash", "evidence_items", ["sha256_hash"], unique=False)
    op.create_index("ix_evidence_items_status", "evidence_items", ["status"], unique=False)
    op.create_index("ix_evidence_items_uploader_id", "evidence_items", ["uploader_id"], unique=False)

    # 2. evidence_custody_events
    op.create_table(
        "evidence_custody_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("previous_event_hash", sa.String(length=64), nullable=False),
        sa.Column("event_hash", sa.String(length=64), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence_items.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_evidence_custody_events_action", "evidence_custody_events", ["action"], unique=False
    )
    op.create_index(
        "ix_evidence_custody_events_actor_id", "evidence_custody_events", ["actor_id"], unique=False
    )
    op.create_index(
        "ix_evidence_custody_events_event_hash", "evidence_custody_events", ["event_hash"], unique=False
    )
    op.create_index(
        "ix_evidence_custody_events_event_time", "evidence_custody_events", ["event_time"], unique=False
    )
    op.create_index(
        "ix_evidence_custody_events_evidence_id", "evidence_custody_events", ["evidence_id"], unique=False
    )
    op.create_index(
        "ix_evidence_custody_events_sequence_number",
        "evidence_custody_events",
        ["sequence_number"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema by removing Phase 5 Evidence Vault tables."""
    op.drop_table("evidence_custody_events")
    op.drop_table("evidence_items")
