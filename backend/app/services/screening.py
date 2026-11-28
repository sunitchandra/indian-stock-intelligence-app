"""Deterministic, provisional screening using stored daily candles only."""
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.candle import Candle
from app.models.instrument import Instrument
from app.services.kite import IST


def screen_universe(db: Session, as_of: date, exchange: str | None, min_price: Decimal,
                    max_price: Decimal, min_avg_volume: int, min_avg_turnover: Decimal,
                    volume_multiple: Decimal, lookback: int, limit: int | None, unusual_only: bool = False) -> dict:
    # Restrict each instrument to its latest candles at or before the requested
    # date. An additional prior session is required for unusual-volume comparison.
    ranked = select(
        Candle.instrument_id, Candle.timestamp, Candle.close, Candle.volume,
        func.row_number().over(partition_by=Candle.instrument_id, order_by=Candle.timestamp.desc()).label("rn"),
    ).join(Instrument, Instrument.id == Candle.instrument_id).where(
        Instrument.is_active.is_(True), Instrument.exchange.in_(["NSE", "BSE"]),
        Instrument.segment == Instrument.exchange, Instrument.instrument_type == "EQ",
        Instrument.security_class == "ordinary_equity",
        Candle.interval == "day", Candle.timestamp < datetime.combine(as_of + timedelta(days=1), time.min, tzinfo=IST),
        *([Instrument.exchange == exchange] if exchange else []),
    ).subquery()
    rows = db.execute(select(Instrument.id, Instrument.exchange, Instrument.tradingsymbol, Instrument.name,
                             ranked.c.timestamp, ranked.c.close, ranked.c.volume).join(
        ranked, ranked.c.instrument_id == Instrument.id).where(ranked.c.rn <= lookback + 1).order_by(
        Instrument.id, ranked.c.rn)).all()
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row.id, row.exchange, row.tradingsymbol, row.name)].append(row)
    results = []
    insufficient = stale = 0
    for (instrument_id, market, symbol, name), bars in grouped.items():
        if len(bars) < lookback + 1:
            insufficient += 1
            continue
        latest = bars[0]
        stamp = latest.timestamp
        latest_date = (stamp.replace(tzinfo=IST) if stamp.tzinfo is None else stamp.astimezone(IST)).date()
        # No verified calendar yet: explicitly expose the age and omit records
        # older than seven calendar days to avoid treating old quotes as current.
        age_days = (as_of - latest_date).days
        if age_days > 7:
            stale += 1
            continue
        prior = bars[1:]
        avg_volume = sum(Decimal(bar.volume) for bar in prior) / lookback
        avg_turnover = sum(bar.close * bar.volume for bar in prior) / lookback
        relative_volume = Decimal(latest.volume) / avg_volume if avg_volume else None
        if not (min_price <= latest.close <= max_price and avg_volume >= min_avg_volume and avg_turnover >= min_avg_turnover):
            continue
        if unusual_only and (relative_volume is None or relative_volume < volume_multiple):
            continue
        results.append({"instrument_id": instrument_id, "exchange": market, "symbol": symbol, "name": name,
                        "date": latest_date, "age_days": age_days, "close": latest.close, "volume": latest.volume,
                        "avg_volume": round(avg_volume, 2), "avg_turnover": round(avg_turnover, 2),
                        "relative_volume": round(relative_volume, 2) if relative_volume is not None else None,
                        "unusual_volume": relative_volume is not None and relative_volume >= volume_multiple})
    results.sort(key=lambda item: (-(item["relative_volume"] or Decimal(0)), item["exchange"], item["symbol"]))
    eligible_count = db.scalar(select(func.count()).select_from(Instrument).where(
        Instrument.is_active.is_(True), Instrument.security_class == "ordinary_equity",
        Instrument.exchange.in_(["NSE", "BSE"]), Instrument.segment == Instrument.exchange,
        Instrument.instrument_type == "EQ", *([Instrument.exchange == exchange] if exchange else []))) or 0
    return {"as_of": as_of, "lookback": lookback, "eligible_instruments": eligible_count,
            "without_candles": max(eligible_count - len(grouped), 0), "instruments_with_data": len(grouped),
            "insufficient_history": insufficient, "stale": stale, "matches": len(results), "items": results[:limit],
            "notice": "Only explicitly classified ordinary equities are included; unknown instruments are excluded. Data coverage and exchange calendars are incomplete. Turnover is estimated as daily close × volume, not actual traded value."}
