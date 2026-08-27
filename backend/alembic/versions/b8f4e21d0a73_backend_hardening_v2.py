"""backend hardening v2

Revision ID: b8f4e21d0a73
Revises: 6d655eaebfbc
Create Date: 2026-08-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b8f4e21d0a73"
down_revision: Union[str, None] = "6d655eaebfbc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("ai_tool_proposals", sa.Column("resource_type", sa.String(80), server_default="Lead", nullable=False))
    op.add_column("ai_tool_proposals", sa.Column("resource_id", sa.String(64), server_default="legacy", nullable=False))
    op.add_column("ai_tool_proposals", sa.Column("policy_decision", sa.String(30), server_default="PENDING", nullable=False))
    op.create_index("ix_ai_tool_proposals_resource_id", "ai_tool_proposals", ["resource_id"])
    op.create_index("ix_ai_tool_proposals_policy_decision", "ai_tool_proposals", ["policy_decision"])
    op.create_index("ix_ai_tool_proposals_created_at", "ai_tool_proposals", ["created_at"])

    op.add_column("automation_node_runs", sa.Column("request_id", sa.String(80), server_default="legacy", nullable=False))
    op.add_column("automation_node_runs", sa.Column("correlation_id", sa.String(80), server_default="legacy", nullable=False))
    op.create_index("ix_automation_node_runs_request_id", "automation_node_runs", ["request_id"])
    op.create_index("ix_automation_node_runs_correlation_id", "automation_node_runs", ["correlation_id"])

    op.add_column("outbox_events", sa.Column("last_error", sa.Text(), nullable=True))
    op.add_column("outbox_events", sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_outbox_events_next_attempt_at", "outbox_events", ["next_attempt_at"])

    op.drop_index("ix_call_analyses_call_id", table_name="call_analyses")
    op.create_index("ix_call_analyses_call_id", "call_analyses", ["call_id"], unique=False)
    op.add_column("call_analyses", sa.Column("provider", sa.String(50), server_default="legacy", nullable=False))
    op.add_column("call_analyses", sa.Column("prompt_version", sa.String(40), server_default="call-analysis-v1", nullable=False))
    op.add_column("call_analyses", sa.Column("follow_up_required", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("call_analyses", sa.Column("recommended_action", sa.Text(), server_default="", nullable=False))
    op.create_index("ix_call_analyses_created_at", "call_analyses", ["created_at"])

    op.create_table(
        "knowledge_chunks",
        sa.Column("document_id", sa.String(64), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("access_level", sa.String(30), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("organization_id", sa.String(64), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["knowledge_documents.id"]),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.UniqueConstraint("document_id", "chunk_index"),
    )
    for column in ("document_id", "access_level", "checksum", "created_at", "organization_id"):
        op.create_index(f"ix_knowledge_chunks_{column}", "knowledge_chunks", [column])


def downgrade() -> None:
    op.drop_table("knowledge_chunks")
    op.drop_index("ix_call_analyses_created_at", table_name="call_analyses")
    for column in ("recommended_action", "follow_up_required", "prompt_version", "provider"):
        op.drop_column("call_analyses", column)
    op.drop_index("ix_call_analyses_call_id", table_name="call_analyses")
    op.create_index("ix_call_analyses_call_id", "call_analyses", ["call_id"], unique=True)
    op.drop_index("ix_outbox_events_next_attempt_at", table_name="outbox_events")
    op.drop_column("outbox_events", "next_attempt_at")
    op.drop_column("outbox_events", "last_error")
    op.drop_index("ix_automation_node_runs_correlation_id", table_name="automation_node_runs")
    op.drop_index("ix_automation_node_runs_request_id", table_name="automation_node_runs")
    op.drop_column("automation_node_runs", "correlation_id")
    op.drop_column("automation_node_runs", "request_id")
    op.drop_index("ix_ai_tool_proposals_created_at", table_name="ai_tool_proposals")
    op.drop_index("ix_ai_tool_proposals_policy_decision", table_name="ai_tool_proposals")
    op.drop_index("ix_ai_tool_proposals_resource_id", table_name="ai_tool_proposals")
    op.drop_column("ai_tool_proposals", "policy_decision")
    op.drop_column("ai_tool_proposals", "resource_id")
    op.drop_column("ai_tool_proposals", "resource_type")
