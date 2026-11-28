from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.v1.kite import has_active_session
from app.db.session import get_db
from app.models.broker_session import BrokerSession
from app.models.bulk_history import BulkHistoryJob
from app.models.instrument import Instrument
from app.services.bulk_history import start_worker, worker_lock
from app.services.kite import IST

router = APIRouter(prefix="/historical/bulk", tags=["historical-data"])


def latest(db):
    return db.scalar(select(BulkHistoryJob).order_by(BulkHistoryJob.id.desc()).limit(1))


@router.get("")
def bulk_status(db: Session = Depends(get_db)):
    job = latest(db)
    if job and job.status == "running" and not worker_lock.locked():
        job.status = "paused"
        job.error_summary = "Worker stopped. Resume to continue."
        db.commit()
        db.refresh(job)
    return {"job": job}


@router.post("/start")
def start_bulk(db: Session = Depends(get_db)):
    if not has_active_session(db.query(BrokerSession).filter_by(broker="kite").one_or_none()):
        raise HTTPException(status_code=401, detail="Log in to Kite before starting the import.")
    job = latest(db)
    if worker_lock.locked():
        raise HTTPException(status_code=409, detail="A bulk import is already running.")
    if job and job.status in ("running", "paused"):
        job.status = "running"
        job.error_summary = None
    else:
        total, max_id = db.execute(select(func.count(), func.max(Instrument.id)).where(Instrument.is_active.is_(True))).one()
        if not total:
            raise HTTPException(status_code=400, detail="No active instruments found. Sync instruments first.")
        end = datetime.now(IST).date()
        job = BulkHistoryJob(status="running", start_date=end-timedelta(days=365*5), end_date=end,
                             max_instrument_id=max_id, total=total, last_instrument_id=0,
                             processed=0, failed=0, candles_created=0)
        db.add(job)
    job.heartbeat_at = datetime.now(IST)
    db.commit()
    db.refresh(job)
    try:
        start_worker(job.id)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"job": job}
