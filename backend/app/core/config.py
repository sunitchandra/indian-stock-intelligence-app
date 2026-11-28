from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Indian Stock Intelligence API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"
    kite_api_key: str | None = None
    kite_api_secret: str | None = None
    kite_redirect_url: str = "http://127.0.0.1:8000/api/v1/kite/callback"
    kite_token_encryption_key: str | None = None
    redis_url: str | None = "redis://localhost:6379/0"
    quote_cache_ttl_seconds: int = 900
    market_open_time: str = "09:15"
    market_close_time: str = "15:30"
    market_scheduler_enabled: bool = False
    quote_refresh_interval_minutes: int = 15
    quote_refresh_instrument_ids: list[int] = []
    market_calendar_verified_years: list[int] = []
    daily_screen_enabled: bool = False
    openai_api_key: str | None = None
    openai_model: str = "gpt-5.4-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
