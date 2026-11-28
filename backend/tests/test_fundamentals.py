from datetime import date, datetime
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.fundamentals import annual_metrics, prior_year_period, year_over_year
from types import SimpleNamespace
from scripts.import_infosys_pilot import import_sample
import pytest


def test_yoy_growth_respects_zero_negative_and_leap_year():
    assert year_over_year(Decimal("120"), Decimal("100"))["percent"] == Decimal("20")
    assert year_over_year(Decimal("-5"), Decimal("10"))["percent"] == Decimal("-150")
    assert year_over_year(Decimal("10"), Decimal("0"))["percent"] is None
    assert year_over_year(Decimal("10"), Decimal("-5"))["percent"] is None
    assert year_over_year(None, Decimal("10"))["percent"] is None
    assert prior_year_period(date(2024, 2, 29)) == date(2023, 2, 28)


def test_annual_metrics_formulas_missing_and_nonpositive_denominators():
    record = SimpleNamespace(annual_basic_eps_rupees=Decimal("10"), owners_profit_crore=Decimal("30"), total_debt_crore=Decimal("50"), owners_equity_crore=Decimal("100"), prior_owners_equity_crore=Decimal("200"), ebit_crore=Decimal("40"), capital_employed_crore=Decimal("200"), operating_cash_flow_crore=Decimal("60"), capex_cash_outflow_crore=Decimal("15"))
    result = annual_metrics(record, Decimal("100"))
    assert result == {"price_to_annual_basic_eps": Decimal("10"), "debt_to_equity": Decimal("0.5"), "roe_percent": Decimal("20"), "roce_percent": Decimal("20"), "free_cash_flow_crore": Decimal("45")}
    record.owners_equity_crore = Decimal("0")
    record.annual_basic_eps_rupees = Decimal("-1")
    record.capex_cash_outflow_crore = None
    invalid = annual_metrics(record, Decimal("100"))
    assert invalid["roe_percent"] is None and invalid["debt_to_equity"] is None
    assert invalid["price_to_annual_basic_eps"] is None and invalid["free_cash_flow_crore"] is None


def test_pilot_import_is_idempotent_and_rejects_conflicts():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sample = {"exchange": "NSE", "tradingsymbol": "INFY", "records": [{"period_end": "2024-03-31", "published_date": "2024-05-01", "statement_basis": "consolidated", "revenue_crore": "100", "net_profit_crore": "10", "eps_rupees": "2", "source_name": "Official filing", "source_url": "https://example.com/filing"}]}
    with Session(engine) as db:
        db.add(Instrument(id=1, instrument_token=1, exchange="NSE", tradingsymbol="INFY", segment="NSE", instrument_type="EQ", tick_size=0.05, lot_size=1, last_synced_at=datetime.now(IST)))
        db.commit()
        assert import_sample(db, sample)["created"] == 1
        assert import_sample(db, sample)["unchanged"] == 1
        sample["records"][0]["revenue_crore"] = "200"
        with pytest.raises(ValueError, match="differs"):
            import_sample(db, sample)


def test_quarterly_financials_basis_publication_and_uniqueness():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Instrument(id=1, instrument_token=1, exchange="NSE", tradingsymbol="TEST", segment="NSE", instrument_type="EQ", tick_size=0.05, lot_size=1, last_synced_at=datetime.now(IST)))
        db.commit()
    def override_db():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = override_db
    payload = {"period_end": "2024-03-31", "published_date": "2024-05-01", "statement_basis": "consolidated", "revenue_crore": "123.5", "net_profit_crore": "-4.2", "eps_rupees": "-1.0", "source_name": "Company filing", "source_url": "https://example.com/filing"}
    try:
        with TestClient(app) as client:
            created = client.post("/api/v1/fundamentals/quarterly/1", json=payload)
            assert created.status_code == 201, created.text
            assert client.post("/api/v1/fundamentals/quarterly/1", json=payload).status_code == 409
            assert client.get("/api/v1/fundamentals/quarterly/1?as_of=2024-04-30").json()["items"] == []
            assert len(client.get("/api/v1/fundamentals/quarterly/1?as_of=2024-05-01").json()["items"]) == 1
            assert client.get("/api/v1/fundamentals/quarterly/1?basis=standalone").json()["items"] == []
            invalid = dict(payload, published_date="2024-03-01")
            assert client.post("/api/v1/fundamentals/quarterly/1", json=invalid).status_code == 422
            previous = dict(payload, period_end="2023-03-31", published_date="2023-05-01", revenue_crore="100", net_profit_crore="-10")
            assert client.post("/api/v1/fundamentals/quarterly/1", json=previous).status_code == 201
            statement = client.get("/api/v1/fundamentals/quarterly/1?as_of=2024-05-01&limit=1").json()["items"][0]
            assert Decimal(str(statement["revenue_yoy"]["percent"])) == Decimal("23.5")
            assert statement["net_profit_yoy"]["percent"] is None
            assert statement["prior_year_period"] == "2023-03-31"
            annual = {"period_end": "2024-03-31", "published_date": "2024-05-01", "statement_basis": "consolidated", "annual_basic_eps_rupees": "10", "owners_profit_crore": "30", "owners_equity_crore": "100", "prior_owners_equity_crore": "200", "source_name": "Annual filing", "source_url": "https://example.com/annual"}
            assert client.post("/api/v1/fundamentals/annual/1", json=annual).status_code == 201
            assert client.post("/api/v1/fundamentals/annual/1", json=annual).status_code == 409
            assert client.get("/api/v1/fundamentals/annual/1?as_of=2024-04-30").json()["statement"] is None
            annual_result = client.get("/api/v1/fundamentals/annual/1?as_of=2024-05-01").json()
            assert Decimal(str(annual_result["metrics"]["roe_percent"])) == Decimal(20)
            assert annual_result["metrics"]["price_to_annual_basic_eps"] is None
    finally:
        app.dependency_overrides.clear()
