from alembic import op
import sqlalchemy as sa

revision = "0003_create_instruments"
down_revision = "0002_create_broker_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "instruments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("instrument_token", sa.BigInteger(), nullable=False),
        sa.Column("exchange_token", sa.String(length=32), nullable=True),
        sa.Column("exchange", sa.String(length=10), nullable=False),
        sa.Column("tradingsymbol", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("segment", sa.String(length=20), nullable=False),
        sa.Column("instrument_type", sa.String(length=10), nullable=False),
        sa.Column("tick_size", sa.Numeric(precision=12, scale=4), nullable=False),
        sa.Column("lot_size", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("exchange", "tradingsymbol", name="uq_instruments_exchange_symbol"),
    )
    op.create_index("ix_instruments_instrument_token", "instruments", ["instrument_token"])
    op.create_index("ix_instruments_exchange", "instruments", ["exchange"])
    op.create_index("ix_instruments_is_active", "instruments", ["is_active"])


def downgrade() -> None:
    op.drop_index("ix_instruments_is_active", table_name="instruments")
    op.drop_index("ix_instruments_exchange", table_name="instruments")
    op.drop_index("ix_instruments_instrument_token", table_name="instruments")
    op.drop_table("instruments")
