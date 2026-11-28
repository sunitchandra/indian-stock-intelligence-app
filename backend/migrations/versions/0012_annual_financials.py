from alembic import op
import sqlalchemy as sa

revision = "0012_annual_financials"
down_revision = "0011_financial_statements"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("annual_financials",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("instrument_id", sa.Integer(), sa.ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False), sa.Column("published_date", sa.Date(), nullable=False),
        sa.Column("statement_basis", sa.String(16), nullable=False),
        sa.Column("annual_basic_eps_rupees", sa.Numeric(18, 4)),
        *[sa.Column(name, sa.Numeric(20, 4)) for name in ("owners_profit_crore", "total_debt_crore", "owners_equity_crore", "prior_owners_equity_crore", "ebit_crore", "capital_employed_crore", "operating_cash_flow_crore", "capex_cash_outflow_crore")],
        sa.Column("source_name", sa.String(200), nullable=False), sa.Column("source_url", sa.String(2048), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("instrument_id", "period_end", "statement_basis", name="uq_annual_financials_period_basis"))
    op.create_index("ix_annual_financials_instrument_id", "annual_financials", ["instrument_id"])


def downgrade():
    op.drop_index("ix_annual_financials_instrument_id", table_name="annual_financials")
    op.drop_table("annual_financials")
