"""final hardening

Revision ID: c91e7a4f2d10
Revises: b8f4e21d0a73
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c91e7a4f2d10"
down_revision: str | None = "b8f4e21d0a73"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("sync_runs", sa.Column("records_created", sa.Integer(), server_default="0", nullable=False))
    op.add_column("sync_runs", sa.Column("records_updated", sa.Integer(), server_default="0", nullable=False))
    op.add_column("sync_runs", sa.Column("records_skipped", sa.Integer(), server_default="0", nullable=False))
    op.add_column("sync_runs", sa.Column("duration_ms", sa.Integer(), server_default="0", nullable=False))
    op.create_table(
        "external_crm_mappings",
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("resource_type", sa.String(80), nullable=False),
        sa.Column("external_id", sa.String(160), nullable=False),
        sa.Column("local_id", sa.String(64), nullable=False),
        sa.Column("payload_checksum", sa.String(64), nullable=False),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.UniqueConstraint("organization_id", "provider", "resource_type", "external_id"),
    )
    op.create_index("ix_external_crm_mappings_local_id", "external_crm_mappings", ["local_id"])
    op.create_index("ix_external_crm_mappings_organization_id", "external_crm_mappings", ["organization_id"])


def downgrade() -> None:
    op.drop_table("external_crm_mappings")
    for column in ("duration_ms", "records_skipped", "records_updated", "records_created"):
        op.drop_column("sync_runs", column)
