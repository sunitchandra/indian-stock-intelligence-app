from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1 import kite as kite_router
from app.core.config import Settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
class FakeKiteClient:
    def __init__(self):
        self.access_token = None

    def login_url(self):
        return "https://kite.example/login"

    def generate_session(self, request_token: str, api_secret: str):
        assert request_token == "one-time-token"
        assert api_secret == "test-secret"
        return {"access_token": "private-access-token"}

    def set_access_token(self, access_token: str):
        self.access_token = access_token

    def profile(self):
        assert self.access_token == "private-access-token"
        return {"user_id": "AB1234", "user_name": "Test User"}


def test_kite_login_callback_persists_only_encrypted_token(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    session_factory = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)

    def override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    settings = Settings(
        database_url="sqlite://",
        kite_api_key="test-key",
        kite_api_secret="test-secret",
        kite_token_encryption_key=Fernet.generate_key().decode(),
    )
    monkeypatch.setattr(kite_router, "get_settings", lambda: settings)
    monkeypatch.setattr(kite_router, "create_kite_client", lambda settings, access_token=None: FakeKiteClient())
    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        login_response = client.get("/api/v1/kite/login", follow_redirects=False)
        assert login_response.status_code == 307
        assert login_response.headers["location"] == "https://kite.example/login"

        response = client.get("/api/v1/kite/callback?status=success&request_token=one-time-token")
        assert response.status_code == 200
        assert response.json()["user_id"] == "AB1234"
        assert "access_token" not in response.text

        status_response = client.get("/api/v1/kite/status")
        assert status_response.json()["connected"] is True
        assert status_response.json()["user_id"] == "AB1234"
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
