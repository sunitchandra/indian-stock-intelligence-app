from alembic import op
import sqlalchemy as sa

revision = "0007_market_holidays"
down_revision = "0006_data_quality_issues"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "market_holidays",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exchange", sa.String(length=10), nullable=False),
        sa.Column("holiday_date", sa.Date(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("exchange", "holiday_date", name="uq_market_holidays_exchange_date"),
    )
    op.create_index("ix_market_holidays_exchange", "market_holidays", ["exchange"])
    op.create_index("ix_market_holidays_holiday_date", "market_holidays", ["holiday_date"])


def downgrade() -> None:
    op.drop_index("ix_market_holidays_holiday_date", table_name="market_holidays")
    op.drop_index("ix_market_holidays_exchange", table_name="market_holidays")
    op.drop_table("market_holidays")
