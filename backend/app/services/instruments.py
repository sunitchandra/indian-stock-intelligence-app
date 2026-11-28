import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import StringIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.instrument import Instrument
from app.services.kite import IST

EQUITY_EXCHANGES = {"NSE", "BSE"}


@dataclass(frozen=True)
class InstrumentSyncResult:
    created: int
    updated: int
    deactivated: int
    skipped: int


def _decimal(value: str) -> Decimal:
    return Decimal(value)


def parse_equity_instruments(csv_text: str) -> tuple[dict[tuple[str, str], dict[str, object]], int]:
    """Return valid NSE/BSE cash-equity records keyed by Kite's stable natural key."""
    records: dict[tuple[str, str], dict[str, object]] = {}
    skipped = 0
    for row in csv.DictReader(StringIO(csv_text)):
        exchange = (row.get("exchange") or "").strip().upper()
        symbol = (row.get("tradingsymbol") or "").strip().upper()
        if (
            exchange not in EQUITY_EXCHANGES
            or row.get("instrument_type") != "EQ"
            or row.get("segment") != exchange
        ):
            continue
        try:
            instrument_token = int(row["instrument_token"])
            tick_size = _decimal(row["tick_size"])
            lot_size = int(row["lot_size"])
            if not symbol or instrument_token <= 0 or tick_size <= 0 or lot_size <= 0:
                raise ValueError("invalid instrument fields")
        except (KeyError, TypeError, ValueError, InvalidOperation):
            skipped += 1
            continue
        records[(exchange, symbol)] = {
            "instrument_token": instrument_token,
            "exchange_token": (row.get("exchange_token") or "").strip() or None,
            "exchange": exchange,
            "tradingsymbol": symbol,
            "name": (row.get("name") or "").strip() or None,
            "segment": exchange,
            "instrument_type": "EQ",
            "tick_size": tick_size,
            "lot_size": lot_size,
        }
    return records, skipped


def sync_equity_instruments(db: Session, csv_text: str, now: datetime | None = None) -> InstrumentSyncResult:
    records, skipped = parse_equity_instruments(csv_text)
    synced_at = now or datetime.now(IST)
    existing = {
        (item.exchange, item.tradingsymbol): item
        for item in db.scalars(
            select(Instrument).where(Instrument.exchange.in_(EQUITY_EXCHANGES))
        )
    }
    created = updated = 0
    for key, values in records.items():
        instrument = existing.get(key)
        if instrument is None:
            db.add(Instrument(**values, is_active=True, last_synced_at=synced_at))
            created += 1
            continue
        for field, value in values.items():
            setattr(instrument, field, value)
        instrument.is_active = True
        instrument.last_synced_at = synced_at
        updated += 1

    deactivated = 0
    for key, instrument in existing.items():
        if key not in records and instrument.is_active:
            instrument.is_active = False
            instrument.last_synced_at = synced_at
            deactivated += 1

    db.commit()
    return InstrumentSyncResult(created=created, updated=updated, deactivated=deactivated, skipped=skipped)
