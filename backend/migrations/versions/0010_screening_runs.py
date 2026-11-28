from alembic import op
import sqlalchemy as sa

revision = "0010_screening_runs"
down_revision = "0009_security_class"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("screening_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("parameters", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_screening_runs_as_of", "screening_runs", ["as_of"])


def downgrade():
    op.drop_index("ix_screening_runs_as_of", table_name="screening_runs")
    op.drop_table("screening_runs")
