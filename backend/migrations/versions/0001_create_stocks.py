from alembic import op
import sqlalchemy as sa

revision = "0001_create_stocks"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stocks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exchange", sa.String(length=10), nullable=False),
        sa.Column("symbol", sa.String(length=40), nullable=False),
        sa.Column("company_name", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_stocks_id", "stocks", ["id"])
    op.create_index("ix_stocks_exchange", "stocks", ["exchange"])
    op.create_index("ix_stocks_symbol", "stocks", ["symbol"])


def downgrade() -> None:
    op.drop_index("ix_stocks_symbol", table_name="stocks")
    op.drop_index("ix_stocks_exchange", table_name="stocks")
    op.drop_index("ix_stocks_id", table_name="stocks")
    op.drop_table("stocks")
