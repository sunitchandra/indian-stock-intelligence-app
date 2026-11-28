import json
from typing import Any

from app.core.config import Settings


class QuoteCache:
    """Optional Redis cache; quote persistence remains available if Redis is offline."""

    def __init__(self, settings: Settings):
        self.redis_url = settings.redis_url
        self.ttl = settings.quote_cache_ttl_seconds

    def _client(self):
        if not self.redis_url:
            return None
        try:
            import redis

            client = redis.from_url(self.redis_url, decode_responses=True, socket_connect_timeout=1)
            client.ping()
            return client
        except Exception:
            return None

    @staticmethod
    def _key(instrument_id: int) -> str:
        return f"quote:{instrument_id}"

    def get(self, instrument_id: int) -> dict[str, Any] | None:
        client = self._client()
        if not client:
            return None
        try:
            value = client.get(self._key(instrument_id))
            return json.loads(value) if value else None
        except Exception:
            return None

    def set(self, instrument_id: int, quote: dict[str, Any]) -> None:
        client = self._client()
        if client:
            try:
                client.set(self._key(instrument_id), json.dumps(quote), ex=self.ttl)
            except Exception:
                pass
