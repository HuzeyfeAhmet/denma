"""Coklu kalemli siparis olusturma — unit_price_snapshot dogru kopyalanmali,
her kalem icin stok dogru dusmeli.

APP_ENV=test uv run pytest tests/test_order_create.py -v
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
    return auth_headers(tokens["access_token"]), unique


async def _create_product_with_stock(client, headers, name, price, stock):
    product = (
        await client.post("/products", headers=headers, json={"name": name, "sales_price": price})
    ).json()
    if stock > 0:
        await client.post(
            f"/products/{product['id']}/stock-movements",
            headers=headers,
            json={"movement_type": "in", "quantity": stock},
        )
    return product


async def test_create_multi_item_order(client):
    headers, unique = await _setup_company(client)

    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Ali Veli", "phone": "5321234567", "address": "Merkez Mah. 1"}
        )
    ).json()

    product_a = await _create_product_with_stock(client, headers, f"19L Damacana {unique}", "45.50", 100)
    product_b = await _create_product_with_stock(client, headers, f"12kg Tup {unique}", "500.00", 50)

    response = await client.post(
        "/orders",
        headers=headers,
        json={
            "customer_id": customer["id"],
            "items": [
                {"product_id": product_a["id"], "quantity": 3},
                {"product_id": product_b["id"], "quantity": 2},
            ],
            "note": "Kapiya birakin",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "new"
    assert body["priority"] == "normal"
    assert body["created_via"] == "panel"
    assert body["delivery_address"] == "Merkez Mah. 1"  # musteri adresinden kopyalandi
    assert len(body["items"]) == 2

    items_by_product = {i["product_id"]: i for i in body["items"]}
    assert items_by_product[product_a["id"]]["unit_price_snapshot"] == "45.50"
    assert items_by_product[product_a["id"]]["quantity"] == 3
    assert items_by_product[product_a["id"]]["line_total"] == "136.50"  # 45.50 * 3
    assert items_by_product[product_b["id"]]["unit_price_snapshot"] == "500.00"
    assert items_by_product[product_b["id"]]["line_total"] == "1000.00"

    # Stok her kalem icin dogru dustu.
    prod_a_after = (await client.get(f"/products/{product_a['id']}", headers=headers)).json()
    prod_b_after = (await client.get(f"/products/{product_b['id']}", headers=headers)).json()
    assert prod_a_after["stock_quantity"] == 97  # 100 - 3
    assert prod_b_after["stock_quantity"] == 48  # 50 - 2

    # Stok hareketleri order_fulfillment olarak isaretlendi.
    movements_a = (await client.get(f"/products/{product_a['id']}/stock-movements", headers=headers)).json()
    out_movements = [m for m in movements_a if m["movement_type"] == "out"]
    assert len(out_movements) == 1
    assert out_movements[0]["reference_type"] == "order_fulfillment"
    assert out_movements[0]["reference_id"] == body["id"]


async def test_create_order_with_custom_address(client):
    headers, unique = await _setup_company(client)
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Ayse", "phone": "5331234567", "address": "Kayitli Adres"}
        )
    ).json()
    product = await _create_product_with_stock(client, headers, f"Urun {unique}", "10.00", 20)

    response = await client.post(
        "/orders",
        headers=headers,
        json={
            "customer_id": customer["id"],
            "items": [{"product_id": product["id"], "quantity": 1}],
            "delivery_address": "Farkli Teslimat Adresi",
        },
    )
    assert response.status_code == 201
    assert response.json()["delivery_address"] == "Farkli Teslimat Adresi"


async def test_create_order_urgent_priority(client):
    headers, unique = await _setup_company(client)
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Acil", "phone": "5341234567", "address": "Adres"}
        )
    ).json()
    product = await _create_product_with_stock(client, headers, f"Urun {unique}", "10.00", 20)

    response = await client.post(
        "/orders",
        headers=headers,
        json={
            "customer_id": customer["id"],
            "items": [{"product_id": product["id"], "quantity": 1}],
            "priority": "urgent",
        },
    )
    assert response.status_code == 201
    assert response.json()["priority"] == "urgent"


async def test_create_order_missing_address_returns_422(client):
    headers, unique = await _setup_company(client)
    # Adressiz musteri
    customer = (
        await client.post("/customers", headers=headers, json={"full_name": "Adressiz", "phone": "5351234567"})
    ).json()
    product = await _create_product_with_stock(client, headers, f"Urun {unique}", "10.00", 20)

    response = await client.post(
        "/orders",
        headers=headers,
        json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
    )
    assert response.status_code == 422
