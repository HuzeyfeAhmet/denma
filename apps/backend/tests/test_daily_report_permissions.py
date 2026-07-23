"""operator gün sonu raporuna erişemez (403), sadece firma_admini erişir.

APP_ENV=test uv run pytest tests/test_daily_report_permissions.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _admin_and_operator(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    create = await client.post(
        "/employees",
        headers=admin_headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator",
            "role_name": "operator",
        },
    )
    assert create.status_code == 201, create.text
    login = await client.post(
        "/auth/login",
        json={"company_slug": slug, "email": f"operator-{unique}@example.com", "password": "sifre1234"},
    )
    return admin_headers, auth_headers(login.json()["access_token"])


async def test_operator_cannot_access_reports(client):
    _, operator_headers = await _admin_and_operator(client)

    assert (await client.post("/reports/daily", headers=operator_headers)).status_code == 403
    assert (await client.get("/reports/daily", headers=operator_headers)).status_code == 403
    assert (await client.get("/reports/daily/2026-01-01", headers=operator_headers)).status_code == 403


async def test_firma_admini_can_access_reports(client):
    admin_headers, _ = await _admin_and_operator(client)

    generated = await client.post("/reports/daily", headers=admin_headers)
    assert generated.status_code == 200, generated.text
    assert (await client.get("/reports/daily", headers=admin_headers)).status_code == 200
