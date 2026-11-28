from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.health import router as health_router
from app.api.v1.router import router as v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.market_scheduler import start_market_scheduler, stop_market_scheduler

settings = get_settings()
configure_logging()

@asynccontextmanager
async def lifespan(_: FastAPI):
    start_market_scheduler()
    yield
    stop_market_scheduler()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Foundation API for the Indian Stock Intelligence platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(v1_router, prefix=settings.api_v1_prefix)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "environment": settings.app_env,
        "docs": "/docs",
    }
