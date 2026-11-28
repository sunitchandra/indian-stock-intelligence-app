from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.kite import IST
from app.services.screening import screen_universe
from app.models.instrument import Instrument
from app.models.screening_run import ScreeningRun

router = APIRouter(prefix="/screening", tags=["screening"])


class EquityClassification(BaseModel):
    exchange: str = Field(pattern="^(NSE|BSE)$")
    symbols: list[str] = Field(min_length=1, max_length=5000)
    source: str = Field(min_length=8, max_length=255, description="Source and review date for these ordinary-share classifications")


class ScreenParameters(BaseModel):
    as_of: date | None = None
    exchange: str | None = Field(default=None, pattern="^(NSE|BSE)$")
    min_price: Decimal = Field(default=Decimal("0"), ge=0)
    max_price: Decimal = Field(default=Decimal("1000000"), gt=0)
    min_avg_volume: int = Field(default=0, ge=0)
    min_avg_turnover: Decimal = Field(default=Decimal("0"), ge=0)
    volume_multiple: Decimal = Field(default=Decimal("2"), gt=0)
    lookback: int = Field(default=20, ge=5, le=100)
    unusual_only: bool = False

    @model_validator(mode="after")
    def check_range(self):
        if self.min_price > self.max_price:
            raise ValueError("min_price must not exceed max_price")
        if self.as_of and self.as_of >= datetime.now(IST).date():
            raise ValueError("as_of must be before today; today's candle may be incomplete")
        return self


@router.post("/runs")
def create_screening_run(request: ScreenParameters, db: Session = Depends(get_db)):
    as_of = request.as_of or (datetime.now(IST).date() - timedelta(days=1))
    parameters = jsonable_encoder(request)
    parameters["as_of"] = as_of.isoformat()
    run = ScreeningRun(as_of=as_of, status="running", parameters=parameters)
    db.add(run)
    db.commit()
    db.refresh(run)
    run_id = run.id
    try:
        result = screen_universe(db, as_of, request.exchange, request.min_price, request.max_price,
                                 request.min_avg_volume, request.min_avg_turnover, request.volume_multiple,
                                 request.lookback, None, request.unusual_only)
        run.result = jsonable_encoder(result)
        run.status = "completed"
        run.completed_at = datetime.now(IST)
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        db.rollback()
        run = db.get(ScreeningRun, run_id)
        run.status = "failed"
        run.error_summary = type(exc).__name__
        run.completed_at = datetime.now(IST)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Screening run {run_id} failed; see backend logs.") from exc


@router.get("/runs")
def list_screening_runs(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    runs = db.scalars(select(ScreeningRun).order_by(ScreeningRun.id.desc()).limit(limit)).all()
    return {"items": [{"id": run.id, "as_of": run.as_of, "status": run.status, "parameters": run.parameters,
                       "matches": run.result.get("matches") if run.result else None,
                       "started_at": run.started_at, "completed_at": run.completed_at,
                       "error_summary": run.error_summary} for run in runs]}


@router.get("/runs/{run_id}")
def get_screening_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(ScreeningRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Screening run not found.")
    return run


@router.post("/classify-equities")
def classify_equities(request: EquityClassification, db: Session = Depends(get_db)):
    """Mark explicitly reviewed ordinary shares. Unknown symbols are never auto-included."""
    symbols = {symbol.strip().upper() for symbol in request.symbols if symbol.strip()}
    instruments = db.scalars(select(Instrument).where(Instrument.exchange == request.exchange, Instrument.tradingsymbol.in_(symbols))).all()
    for instrument in instruments:
        instrument.security_class = "ordinary_equity"
        instrument.classification_source = request.source
        instrument.classified_at = datetime.now(IST)
    db.commit()
    return {"classified": len(instruments), "not_found": sorted(symbols - {item.tradingsymbol for item in instruments})}


@router.get("/daily")
def daily_screen(as_of: date | None = None, exchange: str | None = Query(default=None, pattern="^(NSE|BSE)$"),
                 min_price: Decimal = Query(default=0, ge=0), max_price: Decimal = Query(default=1000000, gt=0),
                 min_avg_volume: int = Query(default=0, ge=0), min_avg_turnover: Decimal = Query(default=0, ge=0),
                 volume_multiple: Decimal = Query(default=2, gt=0), lookback: int = Query(default=20, ge=5, le=100),
                 limit: int = Query(default=100, ge=1, le=500), unusual_only: bool = False, db: Session = Depends(get_db)):
    today = datetime.now(IST).date()
    if as_of and as_of > today:
        raise HTTPException(status_code=422, detail="as_of cannot be in the future.")
    if min_price > max_price:
        raise HTTPException(status_code=422, detail="min_price must not exceed max_price.")
    if as_of == today:
        raise HTTPException(status_code=422, detail="Today's candle may be incomplete; choose an earlier date.")
    return screen_universe(db, as_of or (today - timedelta(days=1)), exchange, min_price, max_price, min_avg_volume,
                           min_avg_turnover, volume_multiple, lookback, limit, unusual_only)
