"""Gün sonu raporu cross-tenant izolasyon — Firma A'nın raporu Firma B'ye sızmaz.

APP_ENV=test uv run pytest tests/test_daily_report_isolation.py -v
"""

import uuid
from datetime import datetime, timezone

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


async def _admin(client, label):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"{label} {unique}", admin_email=f"admin-{label}-{unique}@example.com"
    )
    return auth_headers(tokens["access_token"])


async def test_daily_report_is_tenant_isolated(client):
    headers_a = await _admin(client, "A")
    headers_b = await _admin(client, "B")

    # Firma A gunu kapatir (1 gider ile).
    await client.post(
        "/finance/entries", headers=headers_a, json={"entry_type": "expense", "category": "fuel", "amount": "99.00"}
    )
    await client.post("/reports/daily", headers=headers_a)

    # Firma B ayni gunu GET edince 404 (A'nin raporunu goremez).
    get_b = await client.get(f"/reports/daily/{_today()}", headers=headers_b)
    assert get_b.status_code == 404

    # Firma B'nin listesi bos.
    assert (await client.get("/reports/daily", headers=headers_b)).json() == []

    # Firma B kendi gununu kapatirsa, A'nin giderini gormez.
    report_b = (await client.post("/reports/daily", headers=headers_b)).json()
    assert report_b["total_expense"] == "0.00"
