from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.market_holiday import MarketHoliday
from app.services.market_calendar import market_status

router = APIRouter(prefix="/market-calendar", tags=["market-calendar"])


class HolidayRequest(BaseModel):
    exchange: str = Field(pattern="^(NSE|BSE|BOTH)$")
    holiday_date: date
    name: str = Field(min_length=1, max_length=200)


@router.get("/status")
def get_market_status(
    exchange: str = Query(default="NSE", pattern="^(NSE|BSE)$"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    try:
        return market_status(db, settings, exchange)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Market-calendar configuration is invalid.") from exc


@router.get("/holidays")
def list_holidays(
    year: int = Query(..., ge=2020, le=2100),
    exchange: str | None = Query(default=None, pattern="^(NSE|BSE|BOTH)$"),
    db: Session = Depends(get_db),
):
    statement = select(MarketHoliday).where(
        MarketHoliday.holiday_date >= date(year, 1, 1),
        MarketHoliday.holiday_date <= date(year, 12, 31),
    ).order_by(MarketHoliday.holiday_date, MarketHoliday.exchange)
    if exchange:
        statement = statement.where(MarketHoliday.exchange == exchange)
    return {"items": db.scalars(statement).all()}


@router.post("/holidays")
def upsert_holiday(request: HolidayRequest, db: Session = Depends(get_db)):
    holiday = db.scalar(
        select(MarketHoliday).where(
            MarketHoliday.exchange == request.exchange,
            MarketHoliday.holiday_date == request.holiday_date,
        )
    )
    if holiday is None:
        holiday = MarketHoliday(**request.model_dump())
        db.add(holiday)
    else:
        holiday.name = request.name
    db.commit()
    db.refresh(holiday)
    return holiday
