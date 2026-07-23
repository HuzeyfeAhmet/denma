"""Manuel gelir/gider kaydı oluşturma.

APP_ENV=test uv run pytest tests/test_finance_manual_entry.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _admin(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    return auth_headers(tokens["access_token"])


async def test_create_expense_entry(client):
    headers = await _admin(client)
    response = await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "250.75", "description": "Yakit"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["entry_type"] == "expense"
    assert body["category"] == "fuel"
    assert body["amount"] == "250.75"
    assert body["reference_type"] is None
    assert body["reference_id"] is None
    assert body["entry_date"] is not None  # default bugün


async def test_create_income_entry_with_backdated_date(client):
    headers = await _admin(client)
    response = await client.post(
        "/finance/entries",
        headers=headers,
        json={
            "entry_type": "income",
            "category": "manual_income",
            "amount": "100.00",
            "entry_date": "2026-07-01",
            "description": "Gecmis tarihli gelir",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["entry_date"] == "2026-07-01"


async def test_negative_amount_rejected(client):
    headers = await _admin(client)
    response = await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "other_expense", "amount": "-5.00"},
    )
    assert response.status_code == 422


async def test_manual_entry_appears_in_list(client):
    headers = await _admin(client)
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "salary", "amount": "5000.00"},
    )
    listing = await client.get("/finance/entries", headers=headers)
    assert listing.status_code == 200
    cats = [e["category"] for e in listing.json()]
    assert "salary" in cats
