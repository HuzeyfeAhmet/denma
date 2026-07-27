"""POST /auth/change-password — kendi şifresini değiştirme (Faz 19.5).

APP_ENV=test uv run pytest tests/test_auth_change_password.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_change_password_success_and_relogin(client):
    unique = uuid.uuid4().hex[:8]
    email = f"admin-{unique}@example.com"
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=email, admin_password="eskisifre1"
    )
    headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=headers)).json()["slug"]

    resp = await client.post(
        "/auth/change-password",
        headers=headers,
        json={"current_password": "eskisifre1", "new_password": "yenisifre2"},
    )
    assert resp.status_code == 204, resp.text

    # Eski sifreyle giris artik basarisiz.
    old = await client.post(
        "/auth/login", json={"company_slug": slug, "email": email, "password": "eskisifre1"}
    )
    assert old.status_code == 401

    # Yeni sifreyle giris basarili.
    new = await client.post(
        "/auth/login", json={"company_slug": slug, "email": email, "password": "yenisifre2"}
    )
    assert new.status_code == 200


async def test_change_password_wrong_current_rejected(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com", admin_password="dogrusifre1"
    )
    headers = auth_headers(tokens["access_token"])

    resp = await client.post(
        "/auth/change-password",
        headers=headers,
        json={"current_password": "yanlissifre9", "new_password": "yenisifre2"},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "BAD_REQUEST"


async def test_change_password_weak_new_rejected(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com", admin_password="dogrusifre1"
    )
    headers = auth_headers(tokens["access_token"])

    # Rakamsiz / kisa yeni sifre politikaya takilir (422).
    resp = await client.post(
        "/auth/change-password",
        headers=headers,
        json={"current_password": "dogrusifre1", "new_password": "kisa"},
    )
    assert resp.status_code == 422


async def test_change_password_requires_auth(client):
    resp = await client.post(
        "/auth/change-password", json={"current_password": "x", "new_password": "yenisifre2"}
    )
    assert resp.status_code == 401
