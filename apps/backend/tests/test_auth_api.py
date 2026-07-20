from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from src.core.database import get_db
from src.core.exceptions import UnauthorizedError
from src.main import app
from src.schemas.auth import TokenResponse

client = TestClient(app)


@pytest.fixture(autouse=True)
def _override_get_db():
    async def _fake_get_db():
        yield None

    app.dependency_overrides[get_db] = _fake_get_db
    yield
    app.dependency_overrides.pop(get_db, None)


def test_register_company_endpoint_returns_tokens(monkeypatch):
    fake_tokens = TokenResponse(access_token="access-abc", refresh_token="refresh-abc")
    monkeypatch.setattr(
        "src.api.auth.auth_service.register_company", AsyncMock(return_value=fake_tokens)
    )

    response = client.post(
        "/auth/register-company",
        json={
            "company_name": "Ahmet Su Bayii",
            "admin_email": "ahmet@example.com",
            "admin_password": "sifre1234",
            "admin_full_name": "Ahmet Yilmaz",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["access_token"] == "access-abc"
    assert body["token_type"] == "bearer"


def test_register_company_rejects_weak_password():
    response = client.post(
        "/auth/register-company",
        json={
            "company_name": "Ahmet Su Bayii",
            "admin_email": "ahmet@example.com",
            "admin_password": "short",
            "admin_full_name": "Ahmet Yilmaz",
        },
    )

    assert response.status_code == 422


def test_register_company_rejects_password_without_digit():
    response = client.post(
        "/auth/register-company",
        json={
            "company_name": "Ahmet Su Bayii",
            "admin_email": "ahmet@example.com",
            "admin_password": "sifresizsifre",
            "admin_full_name": "Ahmet Yilmaz",
        },
    )

    assert response.status_code == 422


def test_login_endpoint_returns_tokens(monkeypatch):
    fake_tokens = TokenResponse(access_token="access-xyz", refresh_token="refresh-xyz")
    monkeypatch.setattr("src.api.auth.auth_service.login", AsyncMock(return_value=fake_tokens))

    response = client.post(
        "/auth/login",
        json={
            "company_slug": "ahmet-su-bayii",
            "email": "ahmet@example.com",
            "password": "sifre1234",
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"] == "access-xyz"


def test_login_endpoint_propagates_unauthorized_with_consistent_format(monkeypatch):
    async def _raise(*_args, **_kwargs):
        raise UnauthorizedError("Gecersiz kimlik bilgileri.")

    monkeypatch.setattr("src.api.auth.auth_service.login", _raise)

    response = client.post(
        "/auth/login",
        json={"company_slug": "ahmet-su-bayii", "email": "ahmet@example.com", "password": "yanlis1"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_refresh_endpoint_returns_tokens(monkeypatch):
    fake_tokens = TokenResponse(access_token="new-access", refresh_token="new-refresh")
    monkeypatch.setattr(
        "src.api.auth.auth_service.refresh_tokens", AsyncMock(return_value=fake_tokens)
    )

    response = client.post("/auth/refresh", json={"refresh_token": "old-refresh-token"})

    assert response.status_code == 200
    assert response.json()["refresh_token"] == "new-refresh"
