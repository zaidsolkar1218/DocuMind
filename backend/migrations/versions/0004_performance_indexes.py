"""add Phase 14 query indexes

Revision ID: 0004_performance_indexes
Revises: 0003_processing_warnings
"""

from alembic import op
from sqlalchemy import inspect

revision = "0004_performance_indexes"
down_revision = "0003_processing_warnings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    indexes = {table: {item["name"] for item in inspector.get_indexes(table)} for table in ("document_chunks", "conversations", "messages", "research_reports") if table in inspector.get_table_names()}
    definitions = {
        "document_chunks": ("ix_document_chunks_user_document", ["user_id", "document_id"]),
        "conversations": ("ix_conversations_user_updated", ["user_id", "updated_at"]),
        "messages": ("ix_messages_conversation_created", ["conversation_id", "created_at"]),
        "research_reports": ("ix_research_reports_user_status", ["user_id", "status"]),
    }
    for table, (name, columns) in definitions.items():
        if table in indexes and name not in indexes[table]:
            op.create_index(name, table, columns)


def downgrade() -> None:
    for table, name in (("research_reports", "ix_research_reports_user_status"), ("messages", "ix_messages_conversation_created"), ("conversations", "ix_conversations_user_updated"), ("document_chunks", "ix_document_chunks_user_document")):
        op.drop_index(name, table_name=table)
