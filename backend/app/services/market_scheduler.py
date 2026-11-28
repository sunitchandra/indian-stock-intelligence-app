import logging

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.market_calendar import is_market_open

logger = logging.getLogger(__name__)
_scheduler = None


def run_quote_refresh_job() -> None:
    """Refresh only the explicit watchlist, and only while the market is open."""
    settings = get_settings()
    if not settings.quote_refresh_instrument_ids:
        return
    with SessionLocal() as db:
        if not is_market_open(db, settings, "NSE"):
            return
        from app.models.broker_session import BrokerSession
        from app.models.instrument import Instrument
        from app.services.kite import create_kite_client, decrypt_access_token
        from app.services.quote_cache import QuoteCache
        from app.services.quotes import build_quote_record, persist_quote
        from app.services.kite import IST
        from datetime import datetime

        session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
        if not session or not session.is_active:
            logger.warning("Scheduled quote refresh skipped: no active Kite session.")
            return
        instruments = db.scalars(
            select(Instrument).where(
                Instrument.id.in_(settings.quote_refresh_instrument_ids), Instrument.is_active.is_(True)
            )
        ).all()
        if not instruments:
            logger.warning("Scheduled quote refresh skipped: configured instruments were not found.")
            return
        try:
            kite = create_kite_client(settings, decrypt_access_token(session.access_token_encrypted, settings))
            cache = QuoteCache(settings)
            refreshed = 0
            for offset in range(0, len(instruments), 500):
                batch = instruments[offset:offset + 500]
                by_key = {f"{item.exchange}:{item.tradingsymbol}": item for item in batch}
                response_data = kite.quotes(list(by_key))
                snapshots = []
                fetched_at = datetime.now(IST)
                for key, instrument in by_key.items():
                    record = build_quote_record(instrument, response_data.get(key, {}), fetched_at)
                    if record is not None:
                        snapshots.append(persist_quote(db, record))
                db.commit()
                for snapshot in snapshots:
                    db.refresh(snapshot)
                    cache.set(snapshot.instrument_id, {
                        "instrument_id": snapshot.instrument_id,
                        "quoted_at": snapshot.quoted_at.isoformat() if snapshot.quoted_at else None,
                        "fetched_at": snapshot.fetched_at.isoformat(),
                        "last_price": str(snapshot.last_price),
                        "open": str(snapshot.open) if snapshot.open is not None else None,
                        "high": str(snapshot.high) if snapshot.high is not None else None,
                        "low": str(snapshot.low) if snapshot.low is not None else None,
                        "close": str(snapshot.close) if snapshot.close is not None else None,
                        "volume": snapshot.volume,
                        "last_quantity": snapshot.last_quantity,
                    })
                    refreshed += 1
            logger.info("Scheduled quote refresh stored %s snapshots.", refreshed)
        except Exception:
            db.rollback()
            logger.exception("Scheduled quote refresh failed.")


def start_market_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.market_scheduler_enabled or _scheduler is not None:
        return
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
    except ImportError:
        logger.warning("APScheduler is not installed; market scheduler is disabled.")
        return
    _scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    _scheduler.add_job(
        run_quote_refresh_job,
        trigger="interval",
        minutes=settings.quote_refresh_interval_minutes,
        id="periodic_quote_refresh",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("Market scheduler started with %s-minute interval.", settings.quote_refresh_interval_minutes)


def stop_market_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
