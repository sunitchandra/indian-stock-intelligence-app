from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy.orm import Session

from app.models.instrument import Instrument
from app.models.quote_snapshot import QuoteSnapshot
from app.services.kite import IST


def parse_quote_timestamp(value: object) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed.replace(tzinfo=IST) if parsed.tzinfo is None else parsed.astimezone(IST)


def build_quote_record(instrument: Instrument, quote: dict[str, Any], fetched_at: datetime) -> dict[str, Any] | None:
    try:
        last_price = Decimal(str(quote["last_price"]))
        ohlc = quote.get("ohlc") or {}
        open_price = Decimal(str(ohlc["open"])) if ohlc.get("open") is not None else None
        high = Decimal(str(ohlc["high"])) if ohlc.get("high") is not None else None
        low = Decimal(str(ohlc["low"])) if ohlc.get("low") is not None else None
        close = Decimal(str(ohlc["close"])) if ohlc.get("close") is not None else None
        volume = int(quote["volume"]) if quote.get("volume") is not None else None
        last_quantity = int(quote["last_quantity"]) if quote.get("last_quantity") is not None else None
        if last_price < 0 or (volume is not None and volume < 0) or (last_quantity is not None and last_quantity < 0):
            return None
        if None not in (open_price, high, low, close) and (high < max(open_price, close) or low > min(open_price, close) or high < low):
            return None
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return None
    return {
        "instrument_id": instrument.id,
        "quoted_at": parse_quote_timestamp(quote.get("timestamp")),
        "fetched_at": fetched_at,
        "last_price": last_price,
        "open": open_price,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
        "last_quantity": last_quantity,
    }


def persist_quote(db: Session, record: dict[str, Any]) -> QuoteSnapshot:
    snapshot = QuoteSnapshot(**record)
    db.add(snapshot)
    return snapshot
