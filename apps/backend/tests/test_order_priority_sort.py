"""Faz 21: Acil siparişler GET /orders ve GET /orders/my-deliveries'de
gerçekten EN ÜSTTE dönmeli (sadece görsel rozet değil, sıralama garantisi).

APP_ENV=test uv run pytest tests/test_order_priority_sort.py -v
"""

import pytest

from tests._delivery_helpers import (
    advance,
    create_order_ready,
    create_teslimatci,
    setup_company,
)
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _set_priority(client, headers, order_id, priority):
    r = await client.patch(
        f"/orders/{order_id}/priority", headers=headers, json={"priority": priority}
    )
    assert r.status_code == 200, r.text
    return r.json()


async def test_list_orders_returns_urgent_first(client):
    admin, _slug, unique = await setup_company(client)

    # Dört sipariş oluşturulma sırasıyla: o1 < o2 < o3 < o4 (created_at artan).
    o1 = await create_order_ready(client, admin, unique)
    o2 = await create_order_ready(client, admin, unique)
    o3 = await create_order_ready(client, admin, unique)
    o4 = await create_order_ready(client, admin, unique)

    # SONRADAN oluşturulan o2 ve o4'ü acil yap — priority, created_at'i EZMELİ.
    await _set_priority(client, admin, o2["id"], "urgent")
    await _set_priority(client, admin, o4["id"], "urgent")

    listing = (await client.get("/orders", headers=admin)).json()
    positions = {o["id"]: i for i, o in enumerate(listing)}

    urgent_ids = {o2["id"], o4["id"]}
    normal_ids = {o1["id"], o3["id"]}

    # Tüm acil siparişler, tüm normal siparişlerden ÖNCE gelmeli.
    assert max(positions[i] for i in urgent_ids) < min(positions[i] for i in normal_ids)

    # Aynı öncelik içinde created_at ASC (FIFO): o2 önce o4; o1 önce o3.
    assert positions[o2["id"]] < positions[o4["id"]]
    assert positions[o1["id"]] < positions[o3["id"]]


async def test_my_deliveries_returns_urgent_first(client):
    admin, slug, unique = await setup_company(client)
    deliverer_id, deliverer_headers = await create_teslimatci(client, admin, slug, unique)

    # İki sipariş: ikisi de aynı teslimatçıya atanıp OUT_FOR_DELIVERY'e taşınır.
    first = await create_order_ready(client, admin, unique)
    second = await create_order_ready(client, admin, unique)
    for order in (first, second):
        assign = await client.patch(
            f"/orders/{order['id']}/assign-deliverer",
            headers=admin,
            json={"deliverer_id": deliverer_id},
        )
        assert assign.status_code == 200, assign.text
        await advance(client, admin, order["id"], "confirmed", "preparing", "out_for_delivery")

    # Önce oluşturulan 'first' normal kalır; sonraki 'second' acil yapılır —
    # yine de teslimat ekranında 'second' üstte olmalı.
    await _set_priority(client, admin, second["id"], "urgent")

    deliveries = (
        await client.get("/orders/my-deliveries", headers=deliverer_headers)
    ).json()
    ids = [o["id"] for o in deliveries]
    assert ids[0] == second["id"]
    assert ids.index(second["id"]) < ids.index(first["id"])
