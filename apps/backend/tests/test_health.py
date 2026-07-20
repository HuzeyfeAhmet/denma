from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_health_returns_200():
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_expected_fields():
    response = client.get("/health")
    body = response.json()
    assert body["status"] == "ok"
    assert "app" in body
    assert "env" in body
