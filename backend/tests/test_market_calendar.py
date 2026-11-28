from datetime import date, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.base import Base
from app.models.market_holiday import MarketHoliday
from app.services.kite import IST
from app.services.market_calendar import market_status


def test_calendar_fails_closed_until_verified_and_respects_exchange_holidays():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        settings = Settings(database_url="sqlite://", market_calendar_verified_years=[])
        monday = datetime(2026, 11, 30, 10, 0, tzinfo=IST)
        assert market_status(db, settings, "NSE", monday)["is_open"] is False
        settings.market_calendar_verified_years = [2026]
        assert market_status(db, settings, "NSE", monday)["is_open"] is True
        db.add(MarketHoliday(exchange="NSE", holiday_date=date(2026, 11, 30), name="Test holiday"))
        db.commit()
        assert market_status(db, settings, "NSE", monday)["is_open"] is False
        assert market_status(db, settings, "BSE", monday)["is_open"] is True
        assert market_status(db, settings, "BSE", datetime(2026, 11, 29, 10, tzinfo=IST))["is_open"] is False
        assert market_status(db, settings, "BSE", datetime(2026, 11, 30, 15, 30, tzinfo=IST))["is_open"] is False
