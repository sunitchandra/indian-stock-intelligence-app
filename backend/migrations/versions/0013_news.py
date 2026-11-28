from alembic import op
import sqlalchemy as sa

revision = "0013_news"
down_revision = "0012_annual_financials"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("news_items", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(80), nullable=False), sa.Column("title", sa.String(500), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False), sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("source", "url", name="uq_news_source_url"))
    op.create_index("ix_news_items_source", "news_items", ["source"])
    op.create_index("ix_news_items_published_at", "news_items", ["published_at"])
    op.create_table("news_sync_runs", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(80), nullable=False), sa.Column("status", sa.String(20), nullable=False),
        sa.Column("received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_summary", sa.String(300), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade():
    op.drop_table("news_sync_runs")
    op.drop_index("ix_news_items_published_at", table_name="news_items")
    op.drop_index("ix_news_items_source", table_name="news_items")
    op.drop_table("news_items")
