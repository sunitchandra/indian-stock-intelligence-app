from fastapi import APIRouter
from app.api.v1.kite import router as kite_router
from app.api.v1.instruments import router as instruments_router
from app.api.v1.historical import router as historical_router
from app.api.v1.bulk_history import router as bulk_history_router
from app.api.v1.quotes import router as quotes_router
from app.api.v1.data_quality import router as data_quality_router
from app.api.v1.market_calendar import router as market_calendar_router
from app.api.v1.screening import router as screening_router
from app.api.v1.technical import router as technical_router
from app.api.v1.fundamentals import router as fundamentals_router
from app.api.v1.news import router as news_router

router = APIRouter()
router.include_router(kite_router)
router.include_router(instruments_router)
router.include_router(historical_router)
router.include_router(bulk_history_router)
router.include_router(quotes_router)
router.include_router(data_quality_router)
router.include_router(market_calendar_router)
router.include_router(screening_router)
router.include_router(technical_router)
router.include_router(fundamentals_router)
router.include_router(news_router)


@router.get("/system")
def system_info():
    return {
        "application": "Indian Stock Intelligence",
        "milestone": 2,
        "status": "market_data_infrastructure",
    }
