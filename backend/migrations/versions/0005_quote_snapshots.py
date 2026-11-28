from alembic import op
import sqlalchemy as sa

revision = "0005_quote_snapshots"
down_revision = "0004_candles_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quote_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("instrument_id", sa.Integer(), sa.ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quoted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_price", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("open", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("high", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("low", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("close", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("volume", sa.BigInteger(), nullable=True),
        sa.Column("last_quantity", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_quote_snapshots_instrument_id", "quote_snapshots", ["instrument_id"])
    op.create_index("ix_quote_snapshots_quoted_at", "quote_snapshots", ["quoted_at"])
    op.create_index("ix_quote_snapshots_fetched_at", "quote_snapshots", ["fetched_at"])


def downgrade() -> None:
    op.drop_index("ix_quote_snapshots_fetched_at", table_name="quote_snapshots")
    op.drop_index("ix_quote_snapshots_quoted_at", table_name="quote_snapshots")
    op.drop_index("ix_quote_snapshots_instrument_id", table_name="quote_snapshots")
    op.drop_table("quote_snapshots")
