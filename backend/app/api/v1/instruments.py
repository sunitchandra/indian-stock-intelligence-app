from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.v1.kite import configured_settings, has_active_session
from app.core.config import Settings
from app.db.session import get_db
from app.models.broker_session import BrokerSession
from app.models.instrument import Instrument
from app.services.instruments import sync_equity_instruments
from app.services.kite import create_kite_client, decrypt_access_token

router = APIRouter(prefix="/instruments", tags=["instruments"])


@router.post("/sync")
def sync_instruments(
    db: Session = Depends(get_db),
    settings: Settings = Depends(configured_settings),
):
    session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
    if not has_active_session(session):
        raise HTTPException(status_code=401, detail="No active Kite session. Log in again.")
    try:
        kite = create_kite_client(
            settings, decrypt_access_token(session.access_token_encrypted, settings)
        )
        result = sync_equity_instruments(db, kite.instruments_csv())
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Instrument master sync failed.") from exc
    return {"status": "completed", **result.__dict__}


@router.get("")
def list_instruments(
    exchange: str | None = Query(default=None, pattern="^(NSE|BSE)$"),
    query: str | None = Query(default=None, min_length=1, max_length=100),
    active_only: bool = True,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Instrument).order_by(Instrument.exchange, Instrument.tradingsymbol)
    if exchange:
        statement = statement.where(Instrument.exchange == exchange)
    if active_only:
        statement = statement.where(Instrument.is_active.is_(True))
    if query:
        term = f"%{query.strip()}%"
        statement = statement.where(
            or_(Instrument.tradingsymbol.ilike(term), Instrument.name.ilike(term))
        )
    items = db.scalars(statement.offset(offset).limit(limit)).all()
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/{exchange}/{tradingsymbol}")
def get_instrument(exchange: str, tradingsymbol: str, db: Session = Depends(get_db)):
    instrument = db.scalar(
        select(Instrument).where(
            Instrument.exchange == exchange.upper(),
            Instrument.tradingsymbol == tradingsymbol.upper(),
        )
    )
    if instrument is None:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    return instrument
