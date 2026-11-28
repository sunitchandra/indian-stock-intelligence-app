from alembic import op
import sqlalchemy as sa

revision = "0014_news_explanations"
down_revision = "0013_news"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("news_items", sa.Column("explanation", sa.Text(), nullable=True))
    op.add_column("news_items", sa.Column("explanation_model", sa.String(100), nullable=True))
    op.add_column("news_items", sa.Column("explanation_source_hash", sa.String(64), nullable=True))
    op.add_column("news_items", sa.Column("explanation_created_at", sa.DateTime(timezone=True), nullable=True))

def downgrade():
    for name in ("explanation_created_at", "explanation_source_hash", "explanation_model", "explanation"):
        op.drop_column("news_items", name)
