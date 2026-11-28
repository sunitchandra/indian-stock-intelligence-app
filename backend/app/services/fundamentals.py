from calendar import monthrange
from datetime import date
from decimal import Decimal


def prior_year_period(period_end: date) -> date:
    """Preserve month-end quarter boundaries, including leap-year February."""
    year = period_end.year - 1
    if period_end.day == monthrange(period_end.year, period_end.month)[1]:
        return date(year, period_end.month, monthrange(year, period_end.month)[1])
    return date(year, period_end.month, min(period_end.day, monthrange(year, period_end.month)[1]))


def year_over_year(current: Decimal | None, previous: Decimal | None) -> dict:
    if current is None or previous is None:
        return {"percent": None, "reason": "Missing current or prior-year value."}
    if previous <= 0:
        return {"percent": None, "reason": "Prior-year value is zero or negative; a growth percentage may be misleading."}
    return {"percent": (current - previous) / previous * Decimal(100), "reason": None}


def safe_ratio(numerator: Decimal | None, denominator: Decimal | None, scale: int = 1) -> Decimal | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return numerator / denominator * scale


def annual_metrics(financials, price: Decimal | None) -> dict:
    """Return explicitly defined metrics; never substitute zero for missing data."""
    equity, previous = financials.owners_equity_crore, financials.prior_owners_equity_crore
    average_equity = (equity + previous) / 2 if equity is not None and previous is not None and equity > 0 and previous > 0 else None
    operating_cash, capex = financials.operating_cash_flow_crore, financials.capex_cash_outflow_crore
    return {
        "price_to_annual_basic_eps": safe_ratio(price, financials.annual_basic_eps_rupees),
        "debt_to_equity": safe_ratio(financials.total_debt_crore, equity),
        "roe_percent": safe_ratio(financials.owners_profit_crore, average_equity, 100),
        "roce_percent": safe_ratio(financials.ebit_crore, financials.capital_employed_crore, 100),
        "free_cash_flow_crore": operating_cash - capex if operating_cash is not None and capex is not None else None,
    }
