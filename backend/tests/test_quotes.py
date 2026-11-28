from datetime import datetime

from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.quotes import build_quote_record


def test_quote_record_validates_ohlc_and_parses_timestamp():
    instrument = Instrument(
        id=1, instrument_token=408065, exchange="NSE", tradingsymbol="INFY", name="INFOSYS",
        segment="NSE", instrument_type="EQ", tick_size="0.05", lot_size=1,
        is_active=True, last_synced_at=datetime.now(IST),
    )
    record = build_quote_record(
        instrument,
        {
            "timestamp": "2026-11-28 10:15:00",
            "last_price": 1500.25,
            "last_quantity": 3,
            "volume": 100,
            "ohlc": {"open": 1490, "high": 1510, "low": 1485, "close": 1495},
        },
        datetime.now(IST),
    )
    assert record is not None
    assert str(record["last_price"]) == "1500.25"
    assert record["quoted_at"].tzinfo is not None


def test_quote_record_rejects_invalid_ohlc():
    instrument = Instrument(
        id=1, instrument_token=408065, exchange="NSE", tradingsymbol="INFY", name="INFOSYS",
        segment="NSE", instrument_type="EQ", tick_size="0.05", lot_size=1,
        is_active=True, last_synced_at=datetime.now(IST),
    )
    record = build_quote_record(
        instrument,
        {"last_price": 100, "ohlc": {"open": 100, "high": 95, "low": 90, "close": 94}},
        datetime.now(IST),
    )
    assert record is None
