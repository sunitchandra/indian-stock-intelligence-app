from datetime import date, datetime, timedelta
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.candle import Candle
from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.screening import screen_universe


def test_screen_uses_prior_volume_and_excludes_future_and_stale():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for id in (1, 2):
            db.add(Instrument(id=id, instrument_token=id, exchange="NSE", tradingsymbol=f"TEST{id}", segment="NSE", instrument_type="EQ", security_class="ordinary_equity", tick_size=Decimal("0.05"), lot_size=1, is_active=True, last_synced_at=datetime.now(IST)))
        db.flush()
        as_of = date(2026, 11, 28)
        for instrument_id, last_day in ((1, as_of), (2, as_of - timedelta(days=30))):
            for n in range(6):
                db.add(Candle(instrument_id=instrument_id, interval="day", timestamp=datetime.combine(last_day - timedelta(days=n), datetime.min.time(), tzinfo=IST), open=100, high=110, low=90, close=100, volume=300 if n == 0 else 100))
        db.add(Candle(instrument_id=1, interval="day", timestamp=datetime(2026, 11, 29, tzinfo=IST), open=1, high=1, low=1, close=1, volume=1))
        db.commit()
        result = screen_universe(db, as_of, None, Decimal(10), Decimal(500), 50, Decimal(1000), Decimal(2), 5, 100)
        assert result["matches"] == 1
        assert result["stale"] == 1
        assert result["items"][0]["relative_volume"] == Decimal(3)
        assert result["items"][0]["date"] == as_of
        assert result["items"][0]["unusual_volume"] is True
        no_unusual = screen_universe(db, as_of, None, Decimal(10), Decimal(500), 50, Decimal(1000), Decimal(4), 5, 100, True)
        assert no_unusual["matches"] == 0
        no_liquidity = screen_universe(db, as_of, None, Decimal(10), Decimal(500), 50, Decimal(20000), Decimal(2), 5, 100)
        assert no_liquidity["matches"] == 0
        db.get(Instrument, 1).security_class = "unknown"
        db.commit()
        result = screen_universe(db, as_of, None, Decimal(10), Decimal(500), 50, Decimal(1000), Decimal(2), 5, 100)
        assert result["matches"] == 0


def test_screening_run_saves_full_results_and_parameters():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    def override_db():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            response = client.post("/api/v1/screening/runs", json={"as_of": "2021-01-01", "min_price": 10, "unusual_only": True})
            assert response.status_code == 200, response.text
            run = response.json()
            assert run["status"] == "completed"
            assert Decimal(run["parameters"]["min_price"]) == Decimal(10)
            assert run["parameters"]["unusual_only"] is True
            assert run["result"]["matches"] == 0
            stored = client.get(f"/api/v1/screening/runs/{run['id']}").json()
            assert stored["result"] == run["result"]
            invalid = client.post("/api/v1/screening/runs", json={"min_price": 100, "max_price": 10})
            assert invalid.status_code == 422
    finally:
        app.dependency_overrides.clear()
