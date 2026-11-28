from fastapi import APIRouter
from app.api.v1.kite import router as kite_router
from app.api.v1.instruments import router as instruments_router
from app.api.v1.historical import router as historical_router

router = APIRouter()
router.include_router(kite_router)
router.include_router(instruments_router)
router.include_router(historical_router)


@router.get("/system")
def system_info():
    return {
        "application": "Indian Stock Intelligence",
        "milestone": 2,
        "status": "market_data_infrastructure",
    }
