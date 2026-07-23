"""remaining_stock_snapshot rapor anındaki stoğu DONDURUR — sonradan stok değişse
bile geçmiş rapor değişmez.

APP_ENV=test uv run pytest tests/test_daily_report_stock_snapshot.py -v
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


async def test_stock_snapshot_is_frozen(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 50}
    )

    # Raporu olustur -> snapshot stok = 50.
    report = (await client.post("/reports/daily", headers=headers)).json()
    snap = report["remaining_stock_snapshot"]
    assert len(snap) == 1
    assert snap[0]["stock_quantity"] == 50

    # Rapordan SONRA stogu degistir (20 cikis -> 30).
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "out", "quantity": 20}
    )
    # Guncel urun stogu artik 30.
    assert (await client.get(f"/products/{product['id']}", headers=headers)).json()["stock_quantity"] == 30

    # Ama gecmis rapor snapshot'i HALA 50 (donmus).
    fetched = (await client.get(f"/reports/daily/{_today()}", headers=headers)).json()
    assert fetched["remaining_stock_snapshot"][0]["stock_quantity"] == 50
