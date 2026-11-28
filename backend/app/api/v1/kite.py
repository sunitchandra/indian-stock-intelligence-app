from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.broker_session import BrokerSession
from app.services.kite import (
    IST,
    KiteConfigurationError,
    create_kite_client,
    decrypt_access_token,
    encrypt_access_token,
    ensure_kite_configured,
    next_kite_token_expiry,
)

router = APIRouter(prefix="/kite", tags=["kite"])


def configured_settings() -> Settings:
    settings = get_settings()
    try:
        ensure_kite_configured(settings)
    except KiteConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return settings


def has_active_session(session: BrokerSession | None) -> bool:
    if not session or not session.is_active:
        return False
    expires_at = session.expires_at
    if expires_at.tzinfo is None:  # SQLite used by tests does not preserve tzinfo.
        expires_at = expires_at.replace(tzinfo=IST)
    return expires_at > datetime.now(IST)


@router.get("/login")
def start_login(settings: Settings = Depends(configured_settings)):
    """Redirect the user to Zerodha's official login page."""
    return RedirectResponse(url=create_kite_client(settings).login_url(), status_code=307)


@router.get("/callback")
def login_callback(
    request_token: str | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(configured_settings),
):
    if status != "success" or not request_token:
        raise HTTPException(status_code=400, detail="Kite login was not completed successfully.")

    try:
        kite = create_kite_client(settings)
        session_data = kite.generate_session(request_token, api_secret=settings.kite_api_secret)
        access_token = session_data["access_token"]
        kite.set_access_token(access_token)
        profile = kite.profile()
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Kite authentication could not be verified.") from exc

    broker_session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
    if broker_session is None:
        broker_session = BrokerSession(
            broker="kite",
            access_token_encrypted=encrypt_access_token(access_token, settings),
            expires_at=next_kite_token_expiry(),
        )
        db.add(broker_session)
    else:
        broker_session.access_token_encrypted = encrypt_access_token(access_token, settings)
        broker_session.expires_at = next_kite_token_expiry()
        broker_session.is_active = True

    broker_session.user_id = profile.get("user_id")
    broker_session.user_name = profile.get("user_name")
    db.commit()

    return {
        "status": "connected",
        "broker": "kite",
        "user_id": broker_session.user_id,
        "expires_at": broker_session.expires_at,
    }


@router.get("/status")
def connection_status(db: Session = Depends(get_db)):
    session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
    active = has_active_session(session)
    return {
        "configured": bool(get_settings().kite_api_key and get_settings().kite_api_secret),
        "connected": active,
        "user_id": session.user_id if active else None,
        "expires_at": session.expires_at if session else None,
    }


@router.get("/verify")
def verify_connection(
    db: Session = Depends(get_db),
    settings: Settings = Depends(configured_settings),
):
    session = db.query(BrokerSession).filter_by(broker="kite").one_or_none()
    if not has_active_session(session):
        raise HTTPException(status_code=401, detail="No active Kite session. Log in again.")
    try:
        profile = create_kite_client(settings, decrypt_access_token(session.access_token_encrypted, settings)).profile()
    except Exception as exc:
        session.is_active = False
        db.commit()
        raise HTTPException(status_code=502, detail="Kite session verification failed. Log in again.") from exc
    return {"status": "connected", "broker": "kite", "user_id": profile.get("user_id")}
