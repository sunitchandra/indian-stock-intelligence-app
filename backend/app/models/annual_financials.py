from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AnnualFinancials(Base):
    """Source-attributed annual financial inputs; monetary totals are INR crore."""
    __tablename__ = "annual_financials"
    __table_args__ = (UniqueConstraint("instrument_id", "period_end", "statement_basis", name="uq_annual_financials_period_basis"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False, index=True)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    published_date: Mapped[date] = mapped_column(Date, nullable=False)
    statement_basis: Mapped[str] = mapped_column(String(16), nullable=False)
    annual_basic_eps_rupees: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    owners_profit_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    total_debt_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    owners_equity_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    prior_owners_equity_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    ebit_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    capital_employed_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    operating_cash_flow_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    capex_cash_outflow_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
