from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.candle import Candle
from app.models.data_quality_issue import DataQualityIssue
from app.models.instrument import Instrument
from app.models.market_holiday import MarketHoliday
from app.core.config import get_settings
from app.services.data_quality import detect_daily_candle_issues, persist_validation_issues

router = APIRouter(prefix="/data-quality", tags=["data-quality"])


@router.post("/daily/{instrument_id}/validate")
def validate_daily_candles(instrument_id: int, db: Session = Depends(get_db)):
    instrument = db.get(Instrument, instrument_id)
    if not instrument:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    candles = db.scalars(
        select(Candle)
        .where(Candle.instrument_id == instrument_id, Candle.interval == "day")
        .order_by(Candle.timestamp)
    ).all()
    holidays = set(db.scalars(select(MarketHoliday.holiday_date).where(MarketHoliday.exchange.in_([instrument.exchange, "BOTH"])) ))
    verified_years = set(get_settings().market_calendar_verified_years)
    detected = detect_daily_candle_issues(candles, holidays, verified_years)
    issues = persist_validation_issues(db, instrument_id, detected)
    years = sorted({_date.year for candle in candles for _date in [candle.timestamp.date()]})
    return {"instrument_id": instrument_id, "candles_checked": len(candles), "unverified_calendar_years": [year for year in years if year not in verified_years], "open_issues": issues}


@router.get("/issues")
def list_data_quality_issues(
    instrument_id: int | None = Query(default=None),
    status: str = Query(default="open", pattern="^(open|resolved)$"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    statement = select(DataQualityIssue).where(DataQualityIssue.status == status).order_by(DataQualityIssue.last_detected_at.desc())
    if instrument_id is not None:
        statement = statement.where(DataQualityIssue.instrument_id == instrument_id)
    return {"items": db.scalars(statement.limit(limit)).all()}
