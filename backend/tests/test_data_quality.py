from datetime import date, datetime
from decimal import Decimal

from app.models.candle import Candle
from app.services.data_quality import detect_daily_candle_issues, persist_validation_issues
from app.services.kite import IST
from app.db.base import Base
from app.models.instrument import Instrument
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from app.models.data_quality_issue import DataQualityIssue


def candle(timestamp: datetime, close: str = "105") -> Candle:
    return Candle(
        instrument_id=1, interval="day", timestamp=timestamp,
        open=Decimal("100"), high=Decimal("110"), low=Decimal("95"), close=Decimal(close), volume=100,
    )


def test_detect_daily_candle_issues_flags_missing_weekday_gap():
    candles = [
        candle(datetime(2026, 11, 2, tzinfo=IST)),  # Monday
        candle(datetime(2026, 11, 4, tzinfo=IST)),  # Wednesday
    ]
    issues = detect_daily_candle_issues(candles)
    assert [issue.issue_type for issue in issues] == ["missing_weekday_candles"]


def test_detect_daily_candle_issues_flags_bad_values():
    bad = candle(datetime(2026, 11, 2, tzinfo=IST))
    bad.high = Decimal("90")
    issues = detect_daily_candle_issues([bad])
    assert [issue.issue_type for issue in issues] == ["invalid_ohlc"]


def test_holiday_is_not_reported_as_missing():
    candles = [candle(datetime(2026, 11, 2, tzinfo=IST)), candle(datetime(2026, 11, 4, tzinfo=IST))]
    assert detect_daily_candle_issues(candles, {date(2026, 11, 3)}, {2026}) == []
    unverified = detect_daily_candle_issues(candles)
    assert "not verified" in unverified[0].details


def test_validation_findings_are_returned_and_resolved_without_duplicates():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Instrument(id=1, instrument_token=1, exchange="NSE", tradingsymbol="TEST", segment="NSE", instrument_type="EQ", tick_size=Decimal("0.05"), lot_size=1, is_active=True, last_synced_at=datetime.now(IST)))
        db.commit()
        candles = [candle(datetime(2026, 11, 2, tzinfo=IST)), candle(datetime(2026, 11, 4, tzinfo=IST))]
        detected = detect_daily_candle_issues(candles)
        first = persist_validation_issues(db, 1, detected)
        assert first[0].details
        persist_validation_issues(db, 1, detected)
        assert db.scalar(select(func.count()).select_from(DataQualityIssue)) == 1
        persist_validation_issues(db, 1, detect_daily_candle_issues(candles, {date(2026, 11, 3)}, {2026}))
        assert db.scalar(select(DataQualityIssue)).status == "resolved"
