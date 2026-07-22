"""Siparis sonrasi Customer.address degistirilir; siparisteki delivery_address
DEGISMEMELI (adres snapshot'i).

APP_ENV=test uv run pytest tests/test_order_address_snapshot.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_address_snapshot_is_frozen_at_order_time(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    customer = (
        await client.post(
            "/customers",
            headers=headers,
            json={"full_name": "Musteri", "phone": "5321234567", "address": "Ilk Adres Mah."},
        )
    ).json()

    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 50}
    )

    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
        )
    ).json()
    assert order["delivery_address"] == "Ilk Adres Mah."

    # Musterinin adresini degistir.
    patch_response = await client.patch(
        f"/customers/{customer['id']}", headers=headers, json={"address": "Yeni Tasindi Adres"}
    )
    assert patch_response.status_code == 200

    # Mevcut siparisin delivery_address'i DEGISMEDI.
    order_after = (await client.get(f"/orders/{order['id']}", headers=headers)).json()
    assert order_after["delivery_address"] == "Ilk Adres Mah."

    # Yeni bir siparis artik yeni adresi snapshot'lar.
    new_order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
        )
    ).json()
    assert new_order["delivery_address"] == "Yeni Tasindi Adres"
