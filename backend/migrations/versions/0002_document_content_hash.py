"""Add per-user duplicate detection to documents."""

import sqlalchemy as sa
from alembic import op

revision = "0002_document_content_hash"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_columns = {column["name"] for column in inspector.get_columns("documents")}
    if "content_hash" not in existing_columns:
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("documents") as batch:
                batch.add_column(sa.Column("content_hash", sa.String(length=64), nullable=True))
        else:
            op.add_column("documents", sa.Column("content_hash", sa.String(length=64), nullable=True))
    inspector = sa.inspect(bind)
    existing_indexes = {index["name"] for index in inspector.get_indexes("documents")}
    if "ix_documents_content_hash" not in existing_indexes:
        op.create_index("ix_documents_content_hash", "documents", ["content_hash"])
    existing_constraints = {constraint.get("name") for constraint in inspector.get_unique_constraints("documents")}
    if "uq_documents_user_content_hash" not in existing_constraints and bind.dialect.name != "sqlite":
        op.create_unique_constraint("uq_documents_user_content_hash", "documents", ["user_id", "content_hash"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if bind.dialect.name != "sqlite":
        op.drop_constraint("uq_documents_user_content_hash", "documents", type_="unique")
    if "ix_documents_content_hash" in {index["name"] for index in inspector.get_indexes("documents")}:
        op.drop_index("ix_documents_content_hash", table_name="documents")
    if "content_hash" in {column["name"] for column in inspector.get_columns("documents")}:
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("documents") as batch:
                batch.drop_column("content_hash")
        else:
            op.drop_column("documents", "content_hash")

