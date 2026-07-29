"""Faz 22: stok eşiği İLK geçildiğinde firma_admini'ye düşük-stok bildirimi;
eşiğin altındayken yapılan ek çıkışlar tekrar bildirim üretmez (spam yok).

APP_ENV=test uv run pytest tests/test_notification_low_stock.py -v
"""

import uuid

import pytest

from tests._delivery_helpers import setup_company
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _low_stock_notifs(client, headers):
    notifs = (await client.get("/notifications", headers=headers)).json()
    return [n for n in notifs if n["notification_type"] == "low_stock"]


async def test_low_stock_notifies_once_on_threshold_crossing(client):
    admin, _slug, unique = await setup_company(client)
    product = (
        await client.post(
            "/products",
            headers=admin,
            json={
                "name": f"Tup {unique}-{uuid.uuid4().hex[:4]}",
                "sales_price": "45.50",
                "min_stock_level": 5,
            },
        )
    ).json()
    pid = product["id"]

    # Eşiğin üstüne çık (stok 10, eşik 5) — bildirim yok.
    await client.post(
        f"/products/{pid}/stock-movements", headers=admin, json={"movement_type": "in", "quantity": 10}
    )
    assert len(await _low_stock_notifs(client, admin)) == 0

    # Eşiği İLK kez geç (10 → 4, 4 <= 5, previous 10 > 5) — 1 bildirim.
    await client.post(
        f"/products/{pid}/stock-movements", headers=admin, json={"movement_type": "out", "quantity": 6}
    )
    notifs = await _low_stock_notifs(client, admin)
    assert len(notifs) == 1
    assert notifs[0]["reference_type"] == "product"
    assert notifs[0]["reference_id"] == pid

    # Zaten eşiğin altındayken ek çıkış (4 → 3) — YENİ bildirim YOK (spam koruması).
    await client.post(
        f"/products/{pid}/stock-movements", headers=admin, json={"movement_type": "out", "quantity": 1}
    )
    assert len(await _low_stock_notifs(client, admin)) == 1
