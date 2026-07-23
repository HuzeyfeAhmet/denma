"""GET /dashboard/summary — her alanin dogru hesaplandigi.

APP_ENV=test uv run pytest tests/test_dashboard_summary.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _setup_company(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "Adres"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "45.50"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 500}
    )
    return headers, customer["id"], product["id"]


async def _create_order(client, headers, customer_id, product_id, quantity=1):
    return (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": quantity}]},
        )
    ).json()


async def _advance(client, headers, order_id, target):
    resp = await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": target})
    assert resp.status_code == 200, resp.text


async def test_empty_dashboard_is_all_zero(client):
    headers, _, _ = await _setup_company(client)
    summary = (await client.get("/dashboard/summary", headers=headers)).json()
    assert summary["todays_order_count"] == 0
    assert summary["pending_order_count"] == 0
    assert summary["todays_delivered_count"] == 0
    assert summary["todays_revenue"] == "0.00"
    assert summary["active_deliveries_count"] == 0
    assert summary["low_stock_products"] == []


async def test_counts_and_revenue(client):
    headers, customer_id, product_id = await _setup_company(client)

    # 3 siparis olustur (hepsi bugun, NEW). Biri teslim edilecek, biri yolda,
    # biri iptal.
    o1 = await _create_order(client, headers, customer_id, product_id, quantity=2)  # teslim -> ciro
    o2 = await _create_order(client, headers, customer_id, product_id, quantity=1)  # yolda
    o3 = await _create_order(client, headers, customer_id, product_id, quantity=1)  # iptal
    await _create_order(client, headers, customer_id, product_id, quantity=1)  # NEW kalir (bekleyen)

    # o1 -> delivered
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        await _advance(client, headers, o1["id"], s)
    # o2 -> out_for_delivery
    for s in ["confirmed", "preparing", "out_for_delivery"]:
        await _advance(client, headers, o2["id"], s)
    # o3 -> cancelled (NEW'den dogrudan iptal)
    await _advance(client, headers, o3["id"], "cancelled")

    summary = (await client.get("/dashboard/summary", headers=headers)).json()

    # 4 siparis de bugun olusturuldu.
    assert summary["todays_order_count"] == 4
    # Bekleyen: NEW (1) + OUT_FOR_DELIVERY (o2) = 2. (o1 delivered, o3 cancelled sayilmaz.)
    assert summary["pending_order_count"] == 2
    # Bugun teslim edilen: o1.
    assert summary["todays_delivered_count"] == 1
    # Aktif teslimat (out_for_delivery): o2.
    assert summary["active_deliveries_count"] == 1
    # Ciro: sadece o1 (teslim edilen), 2 adet * 45.50 = 91.00.
    assert summary["todays_revenue"] == "91.00"


async def test_cancelled_order_not_in_revenue(client):
    headers, customer_id, product_id = await _setup_company(client)
    order = await _create_order(client, headers, customer_id, product_id, quantity=3)
    await _advance(client, headers, order["id"], "cancelled")

    summary = (await client.get("/dashboard/summary", headers=headers)).json()
    assert summary["todays_revenue"] == "0.00"
    assert summary["todays_delivered_count"] == 0
    # Iptal edilen siparis "bekleyen" degildir.
    assert summary["pending_order_count"] == 0
