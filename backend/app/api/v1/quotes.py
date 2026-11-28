from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.kite import configured_settings, has_active_session
from app.core.config import Settings
from app.db.session import get_db
from app.models.broker_session import BrokerSession
from app.models.instrument import Instrument
from app.models.quote_snapshot import QuoteSnapshot
from app.services.kite import IST, create_kite_client, decrypt_access_token
from app.services.quote_cache import QuoteCache
from app.services.quotes import build_quote_record, persist_quote

router = APIRouter(prefix="/quotes", tags=["market-quotes"])


class QuoteRefreshRequest(BaseModel):
    instrument_ids: list[int] = Field(min_length=1, max_length=500)


def snapshot_payload(snapshot: QuoteSnapshot) -> dict[str, object]:
    return {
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
    }


@router.post("/refresh")
def refresh_quotes(
    request: QuoteRefreshRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(configured_settings),
):
    requested_ids = list(dict.fromkeys(request.instrument_ids))
    instruments = db.scalars(
        select(Instrument).where(Instrument.id.in_(requested_ids), Instrument.is_active.is_(True))
    ).all()
    if len(instruments) != len(requested_ids):
        raise HTTPException(status_code=404, detail="One or more active instruments were not found.")
    session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
    if not has_active_session(session):
        raise HTTPException(status_code=401, detail="No active Kite session. Log in again.")
    by_key = {f"{item.exchange}:{item.tradingsymbol}": item for item in instruments}
    try:
        kite = create_kite_client(settings, decrypt_access_token(session.access_token_encrypted, settings))
        response_data = kite.quotes(list(by_key))
    # except Exception as exc:
    #     raise HTTPException(status_code=502, detail="Quote refresh failed. Check the API response and Kite permissions.") from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Quote refresh failed ({type(exc).__name__}): {exc}",
        ) from exc

    fetched_at = datetime.now(IST)
    snapshots: list[QuoteSnapshot] = []
    rejected = 0
    for key, instrument in by_key.items():
        record = build_quote_record(instrument, response_data.get(key, {}), fetched_at)
        if record is None:
            rejected += 1
            continue
        snapshots.append(persist_quote(db, record))
    db.commit()

    cache = QuoteCache(settings)
    payloads = []
    for snapshot in snapshots:
        db.refresh(snapshot)
        payload = snapshot_payload(snapshot)
        cache.set(snapshot.instrument_id, payload)
        payloads.append(payload)
    return {
        "status": "completed",
        "requested": len(requested_ids),
        "received": len(response_data),
        "stored": len(payloads),
        "rejected_or_missing": rejected,
        "items": payloads,
    }


@router.get("")
def get_latest_quotes(
    instrument_ids: str = Query(..., description="Comma-separated internal instrument IDs, max 500."),
    db: Session = Depends(get_db),
    settings: Settings = Depends(configured_settings),
):
    try:
        ids = list(dict.fromkeys(int(value) for value in instrument_ids.split(",") if value.strip()))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="instrument_ids must be comma-separated integers.") from exc
    if not ids or len(ids) > 500:
        raise HTTPException(status_code=422, detail="Provide between 1 and 500 instrument IDs.")
    cache = QuoteCache(settings)
    quotes = {instrument_id: cache.get(instrument_id) for instrument_id in ids}
    missing = {instrument_id for instrument_id, quote in quotes.items() if quote is None}
    if missing:
        snapshots = db.scalars(
            select(QuoteSnapshot)
            .where(QuoteSnapshot.instrument_id.in_(missing))
            .order_by(QuoteSnapshot.fetched_at.desc())
        ).all()
        for snapshot in snapshots:
            if snapshot.instrument_id in missing:
                quotes[snapshot.instrument_id] = snapshot_payload(snapshot)
                missing.remove(snapshot.instrument_id)
    return {"items": [quotes[instrument_id] for instrument_id in ids if quotes[instrument_id] is not None]}
