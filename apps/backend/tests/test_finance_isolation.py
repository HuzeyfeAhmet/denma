"""Finans cross-tenant izolasyon — Firma A'nın kayıtları/özeti Firma B'ye sızmaz.

APP_ENV=test uv run pytest tests/test_finance_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _admin(client, label):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"{label} {unique}", admin_email=f"admin-{label}-{unique}@example.com"
    )
    return auth_headers(tokens["access_token"])


async def test_finance_is_tenant_isolated(client):
    headers_a = await _admin(client, "A")
    headers_b = await _admin(client, "B")

    # Firma A: gelir + gider.
    await client.post(
        "/finance/entries",
        headers=headers_a,
        json={"entry_type": "income", "category": "manual_income", "amount": "500.00"},
    )
    await client.post(
        "/finance/entries",
        headers=headers_a,
        json={"entry_type": "expense", "category": "fuel", "amount": "100.00"},
    )

    # Firma B hicbir sey gormez.
    entries_b = (await client.get("/finance/entries", headers=headers_b)).json()
    assert entries_b == []

    summary_b = (await client.get("/finance/summary", headers=headers_b)).json()
    assert summary_b["total_income"] == "0.00"
    assert summary_b["total_expense"] == "0.00"

    balance_b = (await client.get("/finance/cash-balance", headers=headers_b)).json()
    assert balance_b["balance"] == "0.00"

    # Firma A kendi rakamlarini gorur (kontrol).
    summary_a = (await client.get("/finance/summary", headers=headers_a)).json()
    assert summary_a["total_income"] == "500.00"
    assert summary_a["net"] == "400.00"
