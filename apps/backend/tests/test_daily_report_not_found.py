"""Oluşturulmamış bir gün için GET → 404 (otomatik oluşturmaz).

APP_ENV=test uv run pytest tests/test_daily_report_not_found.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_get_unreported_day_returns_404(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.get("/reports/daily/2099-01-01", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_get_does_not_auto_create(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    # Bir gunu GET etmeye calis (yok) -> 404.
    await client.get("/reports/daily/2098-06-15", headers=headers)
    # Sessizce olusturulmamis olmali: liste hala bos.
    listing = (await client.get("/reports/daily", headers=headers)).json()
    assert listing == []
