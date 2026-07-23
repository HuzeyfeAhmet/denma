"""KRİTİK: operator finance.* endpoint'lerine HİÇ erişemez (403), sadece
firma_admini erişebilir (finance.manage/finance.view yalnız firma_admini'de).

APP_ENV=test uv run pytest tests/test_finance_permissions.py -v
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
    operator_headers = auth_headers(login.json()["access_token"])
    return admin_headers, operator_headers


async def test_operator_cannot_access_any_finance_endpoint(client):
    _, operator_headers = await _admin_and_operator(client)

    post = await client.post(
        "/finance/entries",
        headers=operator_headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "10.00"},
    )
    assert post.status_code == 403

    assert (await client.get("/finance/entries", headers=operator_headers)).status_code == 403
    assert (await client.get("/finance/summary", headers=operator_headers)).status_code == 403
    assert (await client.get("/finance/cash-balance", headers=operator_headers)).status_code == 403


async def test_firma_admini_can_access_all_finance_endpoints(client):
    admin_headers, _ = await _admin_and_operator(client)

    post = await client.post(
        "/finance/entries",
        headers=admin_headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "10.00"},
    )
    assert post.status_code == 201
    assert (await client.get("/finance/entries", headers=admin_headers)).status_code == 200
    assert (await client.get("/finance/summary", headers=admin_headers)).status_code == 200
    assert (await client.get("/finance/cash-balance", headers=admin_headers)).status_code == 200
