from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_health_returns_200(monkeypatch):
    monkeypatch.setattr("src.api.health._check_database", AsyncMock(return_value=True))
    monkeypatch.setattr("src.api.health._check_redis", AsyncMock(return_value=True))
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_expected_fields(monkeypatch):
    monkeypatch.setattr("src.api.health._check_database", AsyncMock(return_value=True))
    monkeypatch.setattr("src.api.health._check_redis", AsyncMock(return_value=True))
    response = client.get("/health")
    body = response.json()
    assert body["status"] == "ok"
    assert "app" in body
    assert "env" in body
    assert body["checks"] == {"database": "ok", "redis": "ok"}
