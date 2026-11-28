from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.candle import Candle
from app.models.data_quality_issue import DataQualityIssue
from app.models.instrument import Instrument
from app.services.data_quality import detect_daily_candle_issues, persist_validation_issues

router = APIRouter(prefix="/data-quality", tags=["data-quality"])


@router.post("/daily/{instrument_id}/validate")
def validate_daily_candles(instrument_id: int, db: Session = Depends(get_db)):
    if not db.get(Instrument, instrument_id):
        raise HTTPException(status_code=404, detail="Instrument not found.")
    candles = db.scalars(
        select(Candle)
        .where(Candle.instrument_id == instrument_id, Candle.interval == "day")
        .order_by(Candle.timestamp)
    ).all()
    detected = detect_daily_candle_issues(candles)
    issues = persist_validation_issues(db, instrument_id, detected)
    return {"instrument_id": instrument_id, "candles_checked": len(candles), "open_issues": issues}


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
