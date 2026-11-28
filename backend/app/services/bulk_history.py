import logging
import threading
import time
from datetime import datetime, timedelta

from sqlalchemy import select
from app.api.v1.kite import has_active_session
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.broker_session import BrokerSession
from app.models.bulk_history import BulkHistoryJob
from app.models.ingestion_run import IngestionRun
from app.models.instrument import Instrument
from app.services.historical import date_chunks, upsert_daily_candles
from app.services.kite import IST, create_kite_client, decrypt_access_token

logger = logging.getLogger(__name__)
worker_lock = threading.Lock()


def worker(job_id: int) -> None:
    try:
        with SessionLocal() as db:
            while True:
                job = db.get(BulkHistoryJob, job_id)
                db.refresh(job)
                if job.status != "running":
                    return
                session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
                if not has_active_session(session):
                    job.status = "paused"
                    job.error_summary = "Kite session expired. Log in again, then resume."
                    db.commit()
                    return
                instrument = db.scalar(select(Instrument).where(
                    Instrument.id > job.last_instrument_id,
                    Instrument.id <= job.max_instrument_id,
                    Instrument.is_active.is_(True),
                ).order_by(Instrument.id).limit(1))
                if instrument is None:
                    job.status = "completed"
                    job.heartbeat_at = datetime.now(IST)
                    db.commit()
                    return
                run = IngestionRun(job_type="bulk_historical_daily", instrument_id=instrument.id,
                    interval="day", requested_from=job.start_date, requested_to=job.end_date, status="running")
                db.add(run)
                db.commit()
                run_id = run.id
                try:
                    client = create_kite_client(get_settings(), decrypt_access_token(session.access_token_encrypted, get_settings()))
                    for start, end in date_chunks(job.start_date, job.end_date):
                        time.sleep(0.5)
                        rows = client.historical_candles(instrument.instrument_token, "day", start.isoformat(), end.isoformat())
                        result = upsert_daily_candles(db, instrument, rows, start, end)
                        run.candles_received += result.received
                        run.candles_created += result.created
                        run.candles_updated += result.updated
                        run.candles_rejected += result.rejected
                        job.candles_created += result.created
                        job.heartbeat_at = datetime.now(IST)
                        db.commit()
                    run.status = "partial" if run.candles_rejected else "completed"
                    run.completed_at = datetime.now(IST)
                    job.last_instrument_id = instrument.id
                    job.processed += 1
                    job.heartbeat_at = datetime.now(IST)
                    db.commit()
                except Exception as exc:
                    db.rollback()
                    job = db.get(BulkHistoryJob, job_id)
                    run = db.get(IngestionRun, run_id)
                    run.status = "failed"
                    run.error_summary = str(exc)[:1000]
                    run.completed_at = datetime.now(IST)
                    job.status = "paused"
                    job.failed += 1
                    job.error_summary = f"Instrument {instrument.id}: {str(exc)[:800]}"
                    job.heartbeat_at = datetime.now(IST)
                    db.commit()
                    return
    except Exception:
        logger.exception("Bulk historical worker stopped unexpectedly")
    finally:
        worker_lock.release()


def start_worker(job_id: int) -> None:
    if not worker_lock.acquire(blocking=False):
        raise RuntimeError("A bulk import is already running.")
    threading.Thread(target=worker, args=(job_id,), daemon=True, name="bulk-history").start()
