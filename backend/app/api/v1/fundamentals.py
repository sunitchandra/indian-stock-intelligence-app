from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.financial_statement import FinancialStatement
from app.models.annual_financials import AnnualFinancials
from app.models.candle import Candle
from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.fundamentals import annual_metrics, prior_year_period, year_over_year

router = APIRouter(prefix="/fundamentals", tags=["fundamentals"])


class AnnualFinancialsInput(BaseModel):
    period_end: date
    published_date: date
    statement_basis: Literal["consolidated", "standalone"]
    annual_basic_eps_rupees: Decimal | None = Field(default=None, max_digits=18, decimal_places=4)
    owners_profit_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4)
    total_debt_crore: Decimal | None = Field(default=None, ge=0, max_digits=20, decimal_places=4)
    owners_equity_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4)
    prior_owners_equity_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4)
    ebit_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4)
    capital_employed_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4)
    operating_cash_flow_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4)
    capex_cash_outflow_crore: Decimal | None = Field(default=None, ge=0, max_digits=20, decimal_places=4)
    source_name: str = Field(min_length=1, max_length=200)
    source_url: HttpUrl

    @model_validator(mode="after")
    def validate_input(self):
        if not self.period_end <= self.published_date <= datetime.now(IST).date():
            raise ValueError("Publication date must be between period end and today.")
        fields = (self.annual_basic_eps_rupees, self.owners_profit_crore, self.total_debt_crore,
                  self.owners_equity_crore, self.prior_owners_equity_crore, self.ebit_crore,
                  self.capital_employed_crore, self.operating_cash_flow_crore, self.capex_cash_outflow_crore)
        if all(value is None for value in fields):
            raise ValueError("At least one annual financial value is required.")
        return self


@router.post("/annual/{instrument_id}", status_code=201)
def add_annual_financials(instrument_id: int, request: AnnualFinancialsInput, db: Session = Depends(get_db)):
    if db.get(Instrument, instrument_id) is None:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    values = request.model_dump()
    values["source_url"] = str(request.source_url)
    record = AnnualFinancials(instrument_id=instrument_id, **values)
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Annual financials already exist for this instrument, period and basis.") from exc
    db.refresh(record)
    return record


@router.get("/annual/{instrument_id}")
def get_annual_financials(instrument_id: int, basis: Literal["consolidated", "standalone"] = "consolidated",
                          as_of: date | None = None, db: Session = Depends(get_db)):
    if db.get(Instrument, instrument_id) is None:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    today = datetime.now(IST).date()
    if as_of and as_of > today:
        raise HTTPException(status_code=422, detail="as_of cannot be in the future.")
    cutoff = as_of or today
    record = db.scalar(select(AnnualFinancials).where(AnnualFinancials.instrument_id == instrument_id,
        AnnualFinancials.statement_basis == basis, AnnualFinancials.published_date <= cutoff)
        .order_by(AnnualFinancials.period_end.desc(), AnnualFinancials.id.desc()).limit(1))
    if record is None:
        return {"instrument_id": instrument_id, "basis": basis, "as_of": cutoff, "statement": None, "price": None, "metrics": None}
    # Only completed daily bars are used. Historical cutoff never sees future prices.
    price_cutoff = min(cutoff, today - timedelta(days=1))
    candle = db.scalar(select(Candle).where(Candle.instrument_id == instrument_id, Candle.interval == "day",
        Candle.timestamp < datetime.combine(price_cutoff + timedelta(days=1), time.min, tzinfo=IST))
        .order_by(Candle.timestamp.desc()).limit(1))
    price_date = None
    if candle:
        stamp = candle.timestamp.replace(tzinfo=IST) if candle.timestamp.tzinfo is None else candle.timestamp.astimezone(IST)
        price_date = stamp.date()
    price_age = (cutoff - price_date).days if price_date else None
    usable_price = candle.close if candle and price_date >= record.published_date and price_age <= 7 and candle.close > 0 else None
    return {"instrument_id": instrument_id, "basis": basis, "as_of": cutoff, "statement": record,
            "price": {"close": candle.close, "date": price_date, "age_days": price_age, "usable_for_valuation": usable_price is not None} if candle else None,
            "metrics": annual_metrics(record, usable_price),
            "notice": "Annual, source-attributed inputs; price uses a completed stored daily close only when no more than seven calendar days old and not before publication. Results are not recommendations."}


class QuarterlyStatementInput(BaseModel):
    period_end: date
    published_date: date
    statement_basis: Literal["consolidated", "standalone"]
    revenue_crore: Decimal | None = Field(default=None, ge=0, max_digits=20, decimal_places=4, description="Quarterly revenue from operations in INR crore")
    net_profit_crore: Decimal | None = Field(default=None, max_digits=20, decimal_places=4, description="Quarterly profit attributable to owners, in INR crore")
    eps_rupees: Decimal | None = Field(default=None, max_digits=18, decimal_places=4, description="Quarterly basic EPS in INR per share, not annualized")
    source_name: str = Field(min_length=1, max_length=200)
    source_url: HttpUrl

    @model_validator(mode="after")
    def validate_statement(self):
        if self.published_date < self.period_end or self.published_date > datetime.now(IST).date():
            raise ValueError("Publication date must be between period end and today.")
        if self.revenue_crore is None and self.net_profit_crore is None and self.eps_rupees is None:
            raise ValueError("At least one financial figure is required.")
        return self


@router.post("/quarterly/{instrument_id}", status_code=201)
def add_quarterly_statement(instrument_id: int, request: QuarterlyStatementInput, db: Session = Depends(get_db)):
    if db.get(Instrument, instrument_id) is None:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    values = request.model_dump()
    values["source_url"] = str(request.source_url)
    statement = FinancialStatement(instrument_id=instrument_id, **values)
    db.add(statement)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A statement already exists for this instrument, period and basis.") from exc
    db.refresh(statement)
    return statement


@router.get("/quarterly/{instrument_id}")
def quarterly_statements(instrument_id: int, basis: Literal["consolidated", "standalone"] = "consolidated",
                         as_of: date | None = None, limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    if db.get(Instrument, instrument_id) is None:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    cutoff = as_of or datetime.now(IST).date()
    statements = db.scalars(select(FinancialStatement).where(FinancialStatement.instrument_id == instrument_id,
        FinancialStatement.statement_basis == basis, FinancialStatement.published_date <= cutoff)
        .order_by(FinancialStatement.period_end.desc())).all()
    by_period = {item.period_end: item for item in statements}
    items = []
    for statement in statements[:limit]:
        previous = by_period.get(prior_year_period(statement.period_end))
        items.append({"id": statement.id, "period_end": statement.period_end, "published_date": statement.published_date,
                      "statement_basis": statement.statement_basis, "revenue_crore": statement.revenue_crore,
                      "net_profit_crore": statement.net_profit_crore, "eps_rupees": statement.eps_rupees,
                      "source_name": statement.source_name, "source_url": statement.source_url,
                      "prior_year_period": previous.period_end if previous else None,
                      "revenue_yoy": year_over_year(statement.revenue_crore, previous.revenue_crore if previous else None),
                      "net_profit_yoy": year_over_year(statement.net_profit_crore, previous.net_profit_crore if previous else None)})
    return {"instrument_id": instrument_id, "basis": basis, "as_of": cutoff, "items": items,
            "notice": "Figures are source-attributed. Revenue is from operations, profit is attributable to owners, and EPS is basic quarterly EPS. Verify units, basis and sources. Percentages require a positive prior-year value."}
