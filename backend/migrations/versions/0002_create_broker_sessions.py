from alembic import op
import sqlalchemy as sa

revision = "0002_create_broker_sessions"
down_revision = "0001_create_stocks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "broker_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("broker", sa.String(length=32), nullable=False, unique=True),
        sa.Column("user_id", sa.String(length=64), nullable=True),
        sa.Column("user_name", sa.String(length=200), nullable=True),
        sa.Column("access_token_encrypted", sa.String(length=1000), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("broker_sessions")
