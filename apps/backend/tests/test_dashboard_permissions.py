"""Dashboard yetki — operator erişebilir (order.read), Bölüm 3 kararı.

APP_ENV=test uv run pytest tests/test_dashboard_permissions.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_operator_can_access_dashboard(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    create_response = await client.post(
        "/employees",
        headers=admin_headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator Test",
            "role_name": "operator",
        },
    )
    assert create_response.status_code == 201, create_response.text

    login = await client.post(
        "/auth/login",
        json={"company_slug": slug, "email": f"operator-{unique}@example.com", "password": "sifre1234"},
    )
    operator_headers = auth_headers(login.json()["access_token"])

    response = await client.get("/dashboard/summary", headers=operator_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert "todays_revenue" in body
    assert "low_stock_products" in body


async def test_firma_admini_can_access_dashboard(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    response = await client.get("/dashboard/summary", headers=headers)
    assert response.status_code == 200


async def test_unauthenticated_request_rejected(client):
    response = await client.get("/dashboard/summary")
    assert response.status_code == 401
