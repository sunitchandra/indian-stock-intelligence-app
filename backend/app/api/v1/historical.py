from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.kite import configured_settings, has_active_session
from app.core.config import Settings
from app.db.session import get_db
from app.models.broker_session import BrokerSession
from app.models.candle import Candle
from app.models.ingestion_run import IngestionRun
from app.models.instrument import Instrument
from app.services.historical import DAILY_INTERVAL, CandleSyncResult, date_chunks, upsert_daily_candles
from app.services.kite import IST, create_kite_client, decrypt_access_token

router = APIRouter(prefix="/historical", tags=["historical-data"])
INITIAL_BACKFILL_DAYS = 365 * 5


def ist_date(value: datetime) -> date:
    if value.tzinfo is None:
        value = value.replace(tzinfo=IST)
    return value.astimezone(IST).date()


@router.post("/daily/{instrument_id}/sync")
def sync_daily_history(
    instrument_id: int,
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(configured_settings),
):
    instrument = db.get(Instrument, instrument_id)
    if not instrument or not instrument.is_active:
        raise HTTPException(status_code=404, detail="Active instrument not found.")
    session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
    if not has_active_session(session):
        raise HTTPException(status_code=401, detail="No active Kite session. Log in again.")

    end = to_date or datetime.now(IST).date()
    latest = db.scalar(
        select(func.max(Candle.timestamp)).where(
            Candle.instrument_id == instrument.id, Candle.interval == DAILY_INTERVAL
        )
    )
    start = from_date or ((ist_date(latest) + timedelta(days=1)) if latest else end - timedelta(days=INITIAL_BACKFILL_DAYS))
    if start > end:
        raise HTTPException(status_code=422, detail="from_date must not be after to_date.")
    if end > datetime.now(IST).date():
        raise HTTPException(status_code=422, detail="to_date cannot be in the future.")

    run = IngestionRun(
        job_type="historical_daily",
        instrument_id=instrument.id,
        interval=DAILY_INTERVAL,
        requested_from=start,
        requested_to=end,
        status="running",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    totals = CandleSyncResult(received=0, created=0, updated=0, rejected=0)
    try:
        kite = create_kite_client(settings, decrypt_access_token(session.access_token_encrypted, settings))
        for chunk_start, chunk_end in date_chunks(start, end):
            candles = kite.historical_candles(
                instrument.instrument_token, DAILY_INTERVAL, chunk_start.isoformat(), chunk_end.isoformat()
            )
            result = upsert_daily_candles(db, instrument, candles, chunk_start, chunk_end)
            totals = CandleSyncResult(
                received=totals.received + result.received,
                created=totals.created + result.created,
                updated=totals.updated + result.updated,
                rejected=totals.rejected + result.rejected,
            )
    except Exception as exc:
        db.rollback()
        run = db.get(IngestionRun, run.id)
        run.status = "failed"
        run.error_summary = str(exc)[:1000]
        run.completed_at = datetime.now(IST)
        db.commit()
        raise HTTPException(status_code=502, detail="Historical candle sync failed. See ingestion run for details.") from exc

    run.status = "completed" if totals.rejected == 0 else "partial"
    run.candles_received = totals.received
    run.candles_created = totals.created
    run.candles_updated = totals.updated
    run.candles_rejected = totals.rejected
    run.completed_at = datetime.now(IST)
    db.commit()
    return {"run_id": run.id, "status": run.status, **totals.__dict__}


@router.get("/daily/{instrument_id}")
def list_daily_history(
    instrument_id: int,
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    limit: int = Query(default=250, ge=1, le=2000),
    db: Session = Depends(get_db),
):
    statement = select(Candle).where(
        Candle.instrument_id == instrument_id, Candle.interval == DAILY_INTERVAL
    )
    if from_date:
        statement = statement.where(Candle.timestamp >= datetime.combine(from_date, datetime.min.time(), tzinfo=IST))
    if to_date:
        statement = statement.where(Candle.timestamp <= datetime.combine(to_date, datetime.max.time(), tzinfo=IST))
    candles = db.scalars(statement.order_by(Candle.timestamp.desc()).limit(limit)).all()
    return {"instrument_id": instrument_id, "interval": DAILY_INTERVAL, "items": candles}


@router.get("/ingestion-runs")
def list_ingestion_runs(
    instrument_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    statement = select(IngestionRun).order_by(IngestionRun.id.desc()).limit(limit)
    if instrument_id is not None:
        statement = statement.where(IngestionRun.instrument_id == instrument_id)
    return {"items": db.scalars(statement).all()}
