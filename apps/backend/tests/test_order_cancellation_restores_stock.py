"""KRITIK — bir siparis CANCELLED yapildiginda, dusulen stogun TAM olarak
geri geldigi (her kalem icin dogru miktar).

APP_ENV=test uv run pytest tests/test_order_cancellation_restores_stock.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_product_with_stock(client, headers, name, price, stock):
    product = (
        await client.post("/products", headers=headers, json={"name": name, "sales_price": price})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": stock}
    )
    return product


async def test_cancellation_restores_stock_for_all_items(client):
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

    product_a = await _create_product_with_stock(client, headers, f"Urun A {unique}", "10.00", 100)
    product_b = await _create_product_with_stock(client, headers, f"Urun B {unique}", "20.00", 50)

    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={
                "customer_id": customer["id"],
                "items": [
                    {"product_id": product_a["id"], "quantity": 30},
                    {"product_id": product_b["id"], "quantity": 20},
                ],
            },
        )
    ).json()

    # Siparis sonrasi stok dustu.
    assert (await client.get(f"/products/{product_a['id']}", headers=headers)).json()["stock_quantity"] == 70
    assert (await client.get(f"/products/{product_b['id']}", headers=headers)).json()["stock_quantity"] == 30

    # Siparisi iptal et.
    cancel_response = await client.patch(
        f"/orders/{order['id']}/status", headers=headers, json={"status": "cancelled"}
    )
    assert cancel_response.status_code == 200

    # Stok TAM olarak geri geldi.
    assert (await client.get(f"/products/{product_a['id']}", headers=headers)).json()["stock_quantity"] == 100
    assert (await client.get(f"/products/{product_b['id']}", headers=headers)).json()["stock_quantity"] == 50

    # Her urun icin bir de "in" (order_cancellation) hareketi kaydedildi.
    movements_a = (await client.get(f"/products/{product_a['id']}/stock-movements", headers=headers)).json()
    cancellation_movements = [m for m in movements_a if m["reference_type"] == "order_cancellation"]
    assert len(cancellation_movements) == 1
    assert cancellation_movements[0]["movement_type"] == "in"
    assert cancellation_movements[0]["quantity"] == 30
    assert cancellation_movements[0]["reference_id"] == order["id"]


async def test_cancellation_from_preparing_also_restores_stock(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5331234567", "address": "Adres"}
        )
    ).json()
    product = await _create_product_with_stock(client, headers, f"Urun {unique}", "10.00", 40)

    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 15}]},
        )
    ).json()
    assert (await client.get(f"/products/{product['id']}", headers=headers)).json()["stock_quantity"] == 25

    # PREPARING durumuna ilerlet, sonra iptal et.
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "confirmed"})
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "preparing"})
    cancel = await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "cancelled"})
    assert cancel.status_code == 200

    # Ara durumdan da olsa stok geri geldi.
    assert (await client.get(f"/products/{product['id']}", headers=headers)).json()["stock_quantity"] == 40
