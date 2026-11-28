from alembic import op
import sqlalchemy as sa

revision = "0011_financial_statements"
down_revision = "0010_screening_runs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("financial_statements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("instrument_id", sa.Integer(), sa.ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("published_date", sa.Date(), nullable=False),
        sa.Column("statement_basis", sa.String(16), nullable=False),
        sa.Column("revenue_crore", sa.Numeric(20, 4), nullable=True),
        sa.Column("net_profit_crore", sa.Numeric(20, 4), nullable=True),
        sa.Column("eps_rupees", sa.Numeric(18, 4), nullable=True),
        sa.Column("source_name", sa.String(200), nullable=False),
        sa.Column("source_url", sa.String(2048), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("instrument_id", "period_end", "statement_basis", name="uq_financial_statement_period_basis"))
    op.create_index("ix_financial_statements_instrument_id", "financial_statements", ["instrument_id"])


def downgrade():
    op.drop_index("ix_financial_statements_instrument_id", table_name="financial_statements")
    op.drop_table("financial_statements")
