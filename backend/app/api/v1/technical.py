from datetime import date, datetime, time, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.candle import Candle
from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.technical import calculate_indicators

router = APIRouter(prefix="/technical", tags=["technical-analysis"])


@router.get("/daily/{instrument_id}")
def daily_indicators(instrument_id: int, as_of: date | None = Query(default=None), db: Session = Depends(get_db)):
    instrument = db.get(Instrument, instrument_id)
    if not instrument:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    today = datetime.now(IST).date()
    if as_of and as_of >= today:
        raise HTTPException(status_code=422, detail="as_of must be before today; today's candle may be incomplete.")
    cutoff = as_of or today - timedelta(days=1)
    candles = db.scalars(select(Candle).where(Candle.instrument_id == instrument_id, Candle.interval == "day",
        Candle.timestamp < datetime.combine(cutoff + timedelta(days=1), time.min, tzinfo=IST))
        .order_by(Candle.timestamp.desc()).limit(500)).all()
    candles.reverse()
    latest = candles[-1].timestamp if candles else None
    latest_date = (latest.replace(tzinfo=IST) if latest and latest.tzinfo is None else latest.astimezone(IST)).date() if latest else None
    return {"instrument_id": instrument.id, "exchange": instrument.exchange, "symbol": instrument.tradingsymbol,
            "requested_as_of": cutoff, "latest_candle_date": latest_date, "candles_used": len(candles),
            "age_days": (cutoff - latest_date).days if latest_date else None,
            "indicators": calculate_indicators(candles),
            "notice": "Indicators use up to 500 stored daily candles; null means insufficient history. Data may be stale or incomplete; holidays and gaps are not yet fully verified. Not a trading signal."}
