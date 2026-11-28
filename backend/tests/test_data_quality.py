from datetime import datetime
from decimal import Decimal

from app.models.candle import Candle
from app.services.data_quality import detect_daily_candle_issues
from app.services.kite import IST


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
