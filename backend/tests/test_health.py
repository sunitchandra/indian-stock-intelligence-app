from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_system_endpoint():
    response = client.get("/api/v1/system")
    assert response.status_code == 200
    assert response.json()["milestone"] == 2
