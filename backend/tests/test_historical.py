from datetime import date

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.candle import Candle
from app.models.instrument import Instrument
from app.services.historical import date_chunks, parse_candle, upsert_daily_candles
from app.services.kite import IST


def test_parse_kite_timestamp_without_colon_in_offset():
    result = parse_candle(["2026-11-02T00:00:00+0530", 100, 110, 95, 105, 1000])
    assert result is not None
    assert result["timestamp"].utcoffset().total_seconds() == 19800


def test_daily_candle_sync_validates_and_upserts():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    instrument = Instrument(
        instrument_token=408065, exchange="NSE", tradingsymbol="INFY", name="INFOSYS",
        segment="NSE", instrument_type="EQ", tick_size="0.05", lot_size=1,
        is_active=True, last_synced_at=__import__("datetime").datetime.now(IST),
    )
    session.add(instrument)
    session.commit()
    try:
        rows = [
            ["2026-11-26T00:00:00+05:30", 100, 110, 95, 105, 1000],
            ["2026-11-27T00:00:00+05:30", 105, 108, 101, 102, 1500],
            ["2026-11-28T00:00:00+05:30", 100, 90, 95, 98, 100],
        ]
        first = upsert_daily_candles(session, instrument, rows, date(2026, 11, 26), date(2026, 11, 28))
        assert (first.received, first.created, first.updated, first.rejected) == (3, 2, 0, 1)

        update = [["2026-11-27T00:00:00+05:30", 105, 112, 101, 110, 2000]]
        second = upsert_daily_candles(session, instrument, update, date(2026, 11, 27), date(2026, 11, 27))
        assert (second.created, second.updated, second.rejected) == (0, 1, 0)
        candles = session.scalars(select(Candle).order_by(Candle.timestamp)).all()
        assert len(candles) == 2
        assert str(candles[-1].close) == "110.0000"
    finally:
        session.close()
        Base.metadata.drop_all(engine)


def test_date_chunks_limit_requests_to_one_year():
    chunks = list(date_chunks(date(2025, 1, 1), date(2026, 1, 2)))
    assert chunks == [(date(2025, 1, 1), date(2025, 12, 31)), (date(2026, 1, 1), date(2026, 1, 2))]
