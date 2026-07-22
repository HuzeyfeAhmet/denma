"""Siparis olusturulduktan SONRA Product.sales_price degistirilir; mevcut
siparisin unit_price_snapshot'i DEGISMEMELI.

APP_ENV=test uv run pytest tests/test_order_price_snapshot.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_price_snapshot_is_frozen_at_order_time(client):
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
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 50}
    )

    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 2}]},
        )
    ).json()
    assert order["items"][0]["unit_price_snapshot"] == "45.50"

    # Urunun fiyatini degistir.
    patch_response = await client.patch(
        f"/products/{product['id']}", headers=headers, json={"sales_price": "99.99"}
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["sales_price"] == "99.99"

    # Mevcut siparisin snapshot'i DEGISMEDI.
    order_after = (await client.get(f"/orders/{order['id']}", headers=headers)).json()
    assert order_after["items"][0]["unit_price_snapshot"] == "45.50"
    assert order_after["items"][0]["line_total"] == "91.00"  # 45.50 * 2, yeni fiyattan bagimsiz

    # Ama yeni bir siparis artik yeni fiyati snapshot'lar.
    new_order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
        )
    ).json()
    assert new_order["items"][0]["unit_price_snapshot"] == "99.99"
