from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class FinancialStatement(Base):
    """Quarterly revenue and owners' profit in INR crores; EPS is basic INR/share."""
    __tablename__ = "financial_statements"
    __table_args__ = (UniqueConstraint("instrument_id", "period_end", "statement_basis", name="uq_financial_statement_period_basis"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False, index=True)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    published_date: Mapped[date] = mapped_column(Date, nullable=False)
    statement_basis: Mapped[str] = mapped_column(String(16), nullable=False)
    revenue_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    net_profit_crore: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    eps_rupees: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
