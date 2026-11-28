from datetime import date, datetime, time

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.market_holiday import MarketHoliday
from app.services.kite import IST


def session_times(settings: Settings) -> tuple[time, time]:
    try:
        opening, closing = time.fromisoformat(settings.market_open_time), time.fromisoformat(settings.market_close_time)
        if opening.tzinfo or closing.tzinfo or opening >= closing:
            raise ValueError("Invalid session boundaries")
        return opening, closing
    except ValueError as exc:
        raise ValueError("MARKET_OPEN_TIME and MARKET_CLOSE_TIME must use HH:MM format.") from exc


def market_status(db: Session, settings: Settings, exchange: str = "NSE", now: datetime | None = None) -> dict[str, object]:
    exchange = exchange.upper()
    if exchange not in {"NSE", "BSE"}:
        raise ValueError("exchange must be NSE or BSE")
    current = now.astimezone(IST) if now else datetime.now(IST)
    open_time, close_time = session_times(settings)
    holiday = db.scalar(
        select(MarketHoliday).where(
            MarketHoliday.holiday_date == current.date(),
            or_(MarketHoliday.exchange == exchange, MarketHoliday.exchange == "BOTH"),
        )
    )
    weekday = current.weekday() < 5
    verified = current.year in settings.market_calendar_verified_years
    is_open = verified and weekday and holiday is None and open_time <= current.time() < close_time
    if holiday:
        reason = f"holiday: {holiday.name}"
    elif not verified:
        reason = "holiday calendar not verified for this year"
    elif not weekday:
        reason = "weekend"
    elif current.time() < open_time:
        reason = "before market session"
    elif current.time() >= close_time:
        reason = "after market session"
    else:
        reason = "open"
    return {
        "exchange": exchange,
        "checked_at": current,
        "is_open": is_open,
        "reason": reason,
        "calendar_verified": verified,
        "session_open": open_time.isoformat(timespec="minutes"),
        "session_close": close_time.isoformat(timespec="minutes"),
    }


def is_market_open(db: Session, settings: Settings, exchange: str = "NSE", now: datetime | None = None) -> bool:
    return bool(market_status(db, settings, exchange, now)["is_open"])
