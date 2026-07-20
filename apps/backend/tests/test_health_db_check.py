from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from src.main import app

# Bu ortamda gercek bir PostgreSQL/Redis olmadigi icin _check_database/_check_redis
# mock'lanarak hem "saglikli" hem "degraded" senaryolari deterministik test edilir.
client = TestClient(app)


def test_health_reports_ok_when_all_checks_pass(monkeypatch):
    monkeypatch.setattr("src.api.health._check_database", AsyncMock(return_value=True))
    monkeypatch.setattr("src.api.health._check_redis", AsyncMock(return_value=True))
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": "ok", "redis": "ok"}


def test_health_reports_degraded_when_database_down(monkeypatch):
    monkeypatch.setattr("src.api.health._check_database", AsyncMock(return_value=False))
    monkeypatch.setattr("src.api.health._check_redis", AsyncMock(return_value=True))
    response = client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"] == "error"
    assert body["checks"]["redis"] == "ok"


def test_health_reports_degraded_when_redis_down(monkeypatch):
    monkeypatch.setattr("src.api.health._check_database", AsyncMock(return_value=True))
    monkeypatch.setattr("src.api.health._check_redis", AsyncMock(return_value=False))
    response = client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["redis"] == "error"


def test_health_reports_degraded_when_both_down(monkeypatch):
    monkeypatch.setattr("src.api.health._check_database", AsyncMock(return_value=False))
    monkeypatch.setattr("src.api.health._check_redis", AsyncMock(return_value=False))
    response = client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"] == {"database": "error", "redis": "error"}
