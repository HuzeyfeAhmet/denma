"""Teslimatçı sadece kendine atanan siparişleri görür, başkasınınkini görmez.

APP_ENV=test uv run pytest tests/test_delivery_my_deliveries.py -v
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


async def _assign_and_ship(client, admin_headers, order_id, deliverer_id):
    await client.patch(
        f"/orders/{order_id}/assign-deliverer", headers=admin_headers, json={"deliverer_id": deliverer_id}
    )
    await advance(client, admin_headers, order_id, "confirmed", "preparing", "out_for_delivery")


async def test_my_deliveries_response_is_enriched(client):
    """Yanıt müşteri adı/telefon ve ürün adlarıyla zenginleştirilmiş olmalı —
    teslimatçının customer.read/product.read izni olmadan (Faz 20)."""
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)

    order = await create_order_ready(client, admin_headers, unique, quantity=4)
    await _assign_and_ship(client, admin_headers, order["id"], d_id)

    listing = (await client.get("/orders/my-deliveries", headers=d_headers)).json()
    assert len(listing) == 1
    card = listing[0]
    assert card["id"] == order["id"]
    assert card["customer_name"] == "M"  # helper full_name
    assert card["customer_phone"].startswith("+90")  # normalize edilmis
    assert card["delivery_address"] == "A"
    assert len(card["items"]) == 1
    assert card["items"][0]["product_name"].startswith("Urun")
    assert card["items"][0]["quantity"] == 4
    # unit_price gibi finansal alanlar teslimatci yanitinda YOK (yalniz teslimat bilgisi).
    assert "unit_price_snapshot" not in card["items"][0]


async def test_deliverer_sees_only_own_assigned_orders(client):
    admin_headers, slug, unique = await setup_company(client)
    d1_id, d1_headers = await create_teslimatci(client, admin_headers, slug, unique, suffix="a")
    d2_id, d2_headers = await create_teslimatci(client, admin_headers, slug, unique, suffix="b")

    order1 = await create_order_ready(client, admin_headers, unique)
    order2 = await create_order_ready(client, admin_headers, unique)
    await _assign_and_ship(client, admin_headers, order1["id"], d1_id)
    await _assign_and_ship(client, admin_headers, order2["id"], d2_id)

    # d1 sadece order1'i gorur.
    d1_list = (await client.get("/orders/my-deliveries", headers=d1_headers)).json()
    d1_ids = [o["id"] for o in d1_list]
    assert order1["id"] in d1_ids
    assert order2["id"] not in d1_ids

    # d2 sadece order2'yi gorur.
    d2_list = (await client.get("/orders/my-deliveries", headers=d2_headers)).json()
    d2_ids = [o["id"] for o in d2_list]
    assert order2["id"] in d2_ids
    assert order1["id"] not in d2_ids


async def test_my_deliveries_default_only_out_for_delivery(client):
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)

    # Atanmis ama henuz OUT_FOR_DELIVERY olmayan (NEW) siparis.
    new_order = await create_order_ready(client, admin_headers, unique)
    await client.patch(
        f"/orders/{new_order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d_id}
    )

    # Varsayilan liste yalniz OUT_FOR_DELIVERY -> NEW siparis gorunmez.
    listing = (await client.get("/orders/my-deliveries", headers=d_headers)).json()
    assert new_order["id"] not in [o["id"] for o in listing]


async def test_include_delivered_today(client):
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)

    order = await create_order_ready(client, admin_headers, unique)
    await _assign_and_ship(client, admin_headers, order["id"], d_id)
    # Teslimatci teslim eder.
    await client.patch(f"/orders/{order['id']}/status", headers=d_headers, json={"status": "delivered"})

    # Varsayilan (out_for_delivery) -> bos.
    default_list = (await client.get("/orders/my-deliveries", headers=d_headers)).json()
    assert order["id"] not in [o["id"] for o in default_list]

    # include_delivered_today=true -> bugun teslim edilen gorunur.
    with_delivered = (
        await client.get("/orders/my-deliveries?include_delivered_today=true", headers=d_headers)
    ).json()
    assert order["id"] in [o["id"] for o in with_delivered]
