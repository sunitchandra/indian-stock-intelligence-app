from alembic import op
import sqlalchemy as sa

revision = "0009_security_class"
down_revision = "0008_bulk_history"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("instruments", sa.Column("security_class", sa.String(24), nullable=False, server_default="unknown"))
    op.add_column("instruments", sa.Column("classification_source", sa.String(255), nullable=True))
    op.add_column("instruments", sa.Column("classified_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_instruments_security_class", "instruments", ["security_class"])


def downgrade():
    op.drop_index("ix_instruments_security_class", table_name="instruments")
    op.drop_column("instruments", "classified_at")
    op.drop_column("instruments", "classification_source")
    op.drop_column("instruments", "security_class")
