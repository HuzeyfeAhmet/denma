"""KRITIK — 3 kalemli bir sipariste 2. kalem yetersiz stoklu ise: HICBIR
kalemin stogu dusmemeli, HICBIR Order/OrderItem kaydi olusmamali (tam rollback).

APP_ENV=test uv run pytest tests/test_order_create_partial_failure.py -v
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
    if stock > 0:
        await client.post(
            f"/products/{product['id']}/stock-movements",
            headers=headers,
            json={"movement_type": "in", "quantity": stock},
        )
    return product


async def test_partial_stock_failure_rolls_back_entire_order(client):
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

    # 1. ve 3. urun bol stoklu, 2. urun YETERSIZ (sadece 1 adet, 5 istenecek).
    product_1 = await _create_product_with_stock(client, headers, f"Bol Stok 1 {unique}", "10.00", 100)
    product_2 = await _create_product_with_stock(client, headers, f"Az Stok {unique}", "20.00", 1)
    product_3 = await _create_product_with_stock(client, headers, f"Bol Stok 3 {unique}", "30.00", 100)

    response = await client.post(
        "/orders",
        headers=headers,
        json={
            "customer_id": customer["id"],
            "items": [
                {"product_id": product_1["id"], "quantity": 10},
                {"product_id": product_2["id"], "quantity": 5},  # YETERSIZ
                {"product_id": product_3["id"], "quantity": 10},
            ],
        },
    )
    assert response.status_code == 409
    # Hata mesaji hangi urunun yetersiz oldugunu ve mevcut miktari icermeli.
    assert "Az Stok" in response.json()["error"]["message"]
    assert "1" in response.json()["error"]["message"]

    # HICBIR urunun stogu dusmemis olmali — tam rollback.
    p1 = (await client.get(f"/products/{product_1['id']}", headers=headers)).json()
    p2 = (await client.get(f"/products/{product_2['id']}", headers=headers)).json()
    p3 = (await client.get(f"/products/{product_3['id']}", headers=headers)).json()
    assert p1["stock_quantity"] == 100
    assert p2["stock_quantity"] == 1
    assert p3["stock_quantity"] == 100

    # Hicbir Order kaydi olusmamis olmali.
    orders = (await client.get("/orders", headers=headers)).json()
    assert orders == []

    # Ilk kalemin stok hareketi de olusmamis olmali (sadece ilk "in" hareketleri var).
    movements_1 = (await client.get(f"/products/{product_1['id']}/stock-movements", headers=headers)).json()
    assert all(m["movement_type"] == "in" for m in movements_1)
    assert len(movements_1) == 1
