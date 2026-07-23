"""Kasa bakiyesi KÜMÜLATİF (tüm zamanlar) — dönemsel değil.

APP_ENV=test uv run pytest tests/test_finance_cash_balance.py -v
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


async def test_cash_balance_is_income_minus_expense(client):
    headers = await _admin(client)
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "income", "category": "manual_income", "amount": "500.00"},
    )
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "120.00"},
    )
    balance = (await client.get("/finance/cash-balance", headers=headers)).json()
    assert balance["balance"] == "380.00"  # 500 - 120


async def test_cash_balance_is_cumulative_not_periodic(client):
    """Geçmiş tarihli kayıtlar da bakiyeye dahildir — Kasa dönemsel değil,
    gerçek nakit pozisyonudur."""
    headers = await _admin(client)
    # Cok eski tarihli gelir.
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "income", "category": "manual_income", "amount": "1000.00", "entry_date": "2020-01-01"},
    )
    # Bugunku gider.
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "salary", "amount": "200.00"},
    )
    # Filtresiz bakiye eski geliri de kapsar: 1000 - 200 = 800.
    balance = (await client.get("/finance/cash-balance", headers=headers)).json()
    assert balance["balance"] == "800.00"


async def test_cash_balance_as_of_date(client):
    headers = await _admin(client)
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "income", "category": "manual_income", "amount": "100.00", "entry_date": "2026-01-01"},
    )
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "income", "category": "manual_income", "amount": "50.00", "entry_date": "2026-06-01"},
    )
    # 2026-03-01'e kadar -> sadece ilk kayit (100.00).
    balance = (await client.get("/finance/cash-balance?as_of_date=2026-03-01", headers=headers)).json()
    assert balance["balance"] == "100.00"
    assert balance["as_of_date"] == "2026-03-01"


async def test_empty_cash_balance_is_zero(client):
    headers = await _admin(client)
    balance = (await client.get("/finance/cash-balance", headers=headers)).json()
    assert balance["balance"] == "0.00"
