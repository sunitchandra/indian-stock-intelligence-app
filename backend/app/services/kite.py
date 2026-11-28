from datetime import datetime, time, timedelta
from hashlib import sha256
from typing import Any
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet, InvalidToken
import requests

from app.core.config import Settings

IST = ZoneInfo("Asia/Kolkata")


class KiteConfigurationError(RuntimeError):
    pass


def raise_kite_error(response: requests.Response, operation: str) -> None:
    """Raise a safe, actionable Kite error without ever including credentials."""
    if response.ok:
        return
    try:
        payload = response.json()
        error_type = payload.get("error_type", "HTTPError")
        message = payload.get("message", "Kite rejected the request.")
    except ValueError:
        error_type = "HTTPError"
        message = response.reason or "Kite rejected the request."
    raise KiteConfigurationError(f"{operation}: {error_type}: {message}")


class KiteAuthenticationClient:
    """Small client for Kite's authentication endpoints.

    It deliberately avoids importing KiteTicker during API startup; streaming is
    introduced later in Milestone 2 when it is actually needed.
    """

    login_endpoint = "https://kite.zerodha.com/connect/login"
    api_base_url = "https://api.kite.trade"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.access_token: str | None = None

    def login_url(self) -> str:
        return f"{self.login_endpoint}?{urlencode({'v': '3', 'api_key': self.api_key})}"

    def generate_session(self, request_token: str, api_secret: str) -> dict[str, Any]:
        checksum = sha256(f"{self.api_key}{request_token}{api_secret}".encode()).hexdigest()
        response = requests.post(
            f"{self.api_base_url}/session/token",
            headers={"X-Kite-Version": "3"},
            data={"api_key": self.api_key, "request_token": request_token, "checksum": checksum},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("status") != "success" or not payload.get("data", {}).get("access_token"):
            raise KiteConfigurationError("Kite did not return an access token.")
        return payload["data"]

    def set_access_token(self, access_token: str) -> None:
        self.access_token = access_token

    def profile(self) -> dict[str, Any]:
        if not self.access_token:
            raise KiteConfigurationError("Kite access token is unavailable.")
        response = requests.get(
            f"{self.api_base_url}/user/profile",
            headers={
                "X-Kite-Version": "3",
                "Authorization": f"token {self.api_key}:{self.access_token}",
            },
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("status") != "success" or not payload.get("data"):
            raise KiteConfigurationError("Kite did not return a user profile.")
        return payload["data"]

    def instruments_csv(self) -> str:
        """Retrieve Kite's daily instrument master CSV using the active session."""
        if not self.access_token:
            raise KiteConfigurationError("Kite access token is unavailable.")
        response = requests.get(
            f"{self.api_base_url}/instruments",
            headers={
                "X-Kite-Version": "3",
                "Authorization": f"token {self.api_key}:{self.access_token}",
            },
            timeout=60,
        )
        raise_kite_error(response, "Kite instrument master request failed")
        return response.content.decode("utf-8-sig")

    def historical_candles(
        self, instrument_token: int, interval: str, from_date: str, to_date: str
    ) -> list[list[Any]]:
        if not self.access_token:
            raise KiteConfigurationError("Kite access token is unavailable.")
        response = requests.get(
            f"{self.api_base_url}/instruments/historical/{instrument_token}/{interval}",
            headers={"X-Kite-Version": "3", "Authorization": f"token {self.api_key}:{self.access_token}"},
            params={"from": f"{from_date} 00:00:00", "to": f"{to_date} 23:59:59"},
            timeout=60,
        )
        raise_kite_error(response, "Kite historical-data request failed")
        payload = response.json()
        if payload.get("status") != "success":
            raise KiteConfigurationError("Kite did not return historical candles.")
        return payload.get("data", {}).get("candles", [])

    def quotes(self, instruments: list[str]) -> dict[str, dict[str, Any]]:
        if not self.access_token:
            raise KiteConfigurationError("Kite access token is unavailable.")
        response = requests.get(
            f"{self.api_base_url}/quote",
            headers={"X-Kite-Version": "3", "Authorization": f"token {self.api_key}:{self.access_token}"},
            params=[("i", instrument) for instrument in instruments],
            timeout=30,
        )
        raise_kite_error(response, "Kite quote request failed")
        payload = response.json()
        if payload.get("status") != "success":
            raise KiteConfigurationError("Kite quote request did not succeed.")
        return payload.get("data", {})


def ensure_kite_configured(settings: Settings) -> None:
    if not settings.kite_api_key or not settings.kite_api_secret:
        raise KiteConfigurationError("Kite API credentials have not been configured.")
    if not settings.kite_token_encryption_key:
        raise KiteConfigurationError("Kite token encryption key has not been configured.")


def get_fernet(settings: Settings) -> Fernet:
    if not settings.kite_token_encryption_key:
        raise KiteConfigurationError("Kite token encryption key has not been configured.")
    try:
        return Fernet(settings.kite_token_encryption_key.encode())
    except (ValueError, TypeError) as exc:
        raise KiteConfigurationError("Kite token encryption key is invalid.") from exc


def encrypt_access_token(token: str, settings: Settings) -> str:
    return get_fernet(settings).encrypt(token.encode()).decode()


def decrypt_access_token(token: str, settings: Settings) -> str:
    try:
        return get_fernet(settings).decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise KiteConfigurationError("Stored Kite token cannot be decrypted.") from exc


def create_kite_client(settings: Settings, access_token: str | None = None) -> KiteAuthenticationClient:
    if not settings.kite_api_key:
        raise KiteConfigurationError("Kite API key has not been configured.")
    client = KiteAuthenticationClient(api_key=settings.kite_api_key)
    if access_token:
        client.set_access_token(access_token)
    return client


def next_kite_token_expiry(now: datetime | None = None) -> datetime:
    """Kite access tokens expire at 06:00 IST on the following applicable day."""
    current = now.astimezone(IST) if now else datetime.now(IST)
    expiry_date = current.date() + timedelta(days=1 if current.time() >= time(6) else 0)
    return datetime.combine(expiry_date, time(6), tzinfo=IST)
