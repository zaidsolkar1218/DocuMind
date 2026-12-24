"""Store non-fatal document extraction warnings."""

import sqlalchemy as sa
from alembic import op

revision = "0003_processing_warnings"
down_revision = "0002_document_content_hash"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("documents")}
    if "processing_warnings" not in columns:
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("documents") as batch:
                batch.add_column(sa.Column("processing_warnings", sa.JSON(), nullable=True))
        else:
            op.add_column("documents", sa.Column("processing_warnings", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("documents")}
    if "processing_warnings" in columns:
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("documents") as batch:
                batch.drop_column("processing_warnings")
        else:
            op.drop_column("documents", "processing_warnings")

