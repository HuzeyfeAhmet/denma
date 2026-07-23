"""Aynı gün için ikinci kez oluşturma önceki kaydın üzerine yazar (upsert).

APP_ENV=test uv run pytest tests/test_daily_report_regeneration.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _setup(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    return headers


async def test_second_generation_overwrites_same_record(client):
    headers = await _setup(client)

    # Ilk kapatma: 1 gider.
    await client.post(
        "/finance/entries", headers=headers, json={"entry_type": "expense", "category": "fuel", "amount": "30.00"}
    )
    first = (await client.post("/reports/daily", headers=headers)).json()
    assert first["total_expense"] == "30.00"

    # Gec giren bir gider daha; gunu yeniden kapat.
    await client.post(
        "/finance/entries", headers=headers, json={"entry_type": "expense", "category": "salary", "amount": "70.00"}
    )
    second = (await client.post("/reports/daily", headers=headers)).json()

    # AYNI kayit (ayni id) uzerine yazildi, versiyonlanmadi.
    assert second["id"] == first["id"]
    assert second["total_expense"] == "100.00"  # 30 + 70

    # Listede tek bir kayit olmali (mukerrer degil).
    listing = (await client.get("/reports/daily", headers=headers)).json()
    assert len(listing) == 1
    assert listing[0]["id"] == first["id"]
