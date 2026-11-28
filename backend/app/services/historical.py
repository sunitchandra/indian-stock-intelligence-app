from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Iterable
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.candle import Candle
from app.models.instrument import Instrument
from app.services.kite import IST

DAILY_INTERVAL = "day"
MAX_REQUEST_DAYS = 365


@dataclass(frozen=True)
class CandleSyncResult:
    received: int
    created: int
    updated: int
    rejected: int


def date_chunks(start: date, end: date) -> Iterable[tuple[date, date]]:
    current = start
    while current <= end:
        chunk_end = min(current + timedelta(days=MAX_REQUEST_DAYS - 1), end)
        yield current, chunk_end
        current = chunk_end + timedelta(days=1)


def parse_candle(row: list[object]) -> dict[str, object] | None:
    if len(row) < 6:
        return None
    try:
        raw_timestamp = str(row[0]).replace("Z", "+00:00")
        raw_timestamp = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", raw_timestamp)
        timestamp = datetime.fromisoformat(raw_timestamp)
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=IST)
        else:
            timestamp = timestamp.astimezone(IST)
        open_price, high, low, close = (Decimal(str(value)) for value in row[1:5])
        volume = int(row[5])
        open_interest = int(row[6]) if len(row) > 6 and row[6] is not None else None
        if min(open_price, high, low, close) < 0 or volume < 0 or (open_interest is not None and open_interest < 0):
            raise ValueError("negative candle value")
        if high < max(open_price, close) or low > min(open_price, close) or high < low:
            raise ValueError("invalid OHLC relationship")
    except (ValueError, TypeError, InvalidOperation):
        return None
    return {
        "timestamp": timestamp,
        "open": open_price,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
        "open_interest": open_interest,
    }


def normalise_timestamp(timestamp: datetime) -> datetime:
    return timestamp.replace(tzinfo=IST) if timestamp.tzinfo is None else timestamp.astimezone(IST)


def upsert_daily_candles(
    db: Session, instrument: Instrument, rows: list[list[object]], start: date, end: date
) -> CandleSyncResult:
    parsed: dict[datetime, dict[str, object]] = {}
    rejected = 0
    for row in rows:
        candle = parse_candle(row)
        if candle is None:
            rejected += 1
            continue
        timestamp = candle["timestamp"]
        assert isinstance(timestamp, datetime)
        if not start <= timestamp.astimezone(IST).date() <= end:
            rejected += 1
            continue
        parsed[timestamp] = candle

    existing = {
        normalise_timestamp(candle.timestamp): candle
        for candle in db.scalars(
            select(Candle).where(
                Candle.instrument_id == instrument.id,
                Candle.interval == DAILY_INTERVAL,
                Candle.timestamp >= datetime.combine(start, datetime.min.time(), tzinfo=IST),
                Candle.timestamp <= datetime.combine(end, datetime.max.time(), tzinfo=IST),
            )
        )
    }
    created = updated = 0
    for timestamp, values in parsed.items():
        candle = existing.get(timestamp)
        if candle is None:
            db.add(Candle(instrument_id=instrument.id, interval=DAILY_INTERVAL, **values))
            created += 1
        else:
            for field, value in values.items():
                setattr(candle, field, value)
            updated += 1
    db.commit()
    return CandleSyncResult(received=len(rows), created=created, updated=updated, rejected=rejected)
