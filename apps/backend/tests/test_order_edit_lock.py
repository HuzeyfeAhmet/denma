"""PREPARING (ve sonrasi) durumdaki bir siparisin adresi/notu duzenlenemez
(409); NEW/CONFIRMED durumunda duzenlenebilir.

APP_ENV=test uv run pytest tests/test_order_edit_lock.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_order(client, headers, unique):
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "Ilk Adres"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 50}
    )
    return (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
        )
    ).json()


async def test_edit_allowed_in_new_status(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)

    response = await client.patch(
        f"/orders/{order['id']}", headers=headers, json={"delivery_address": "Guncel Adres", "note": "Yeni not"}
    )
    assert response.status_code == 200
    assert response.json()["delivery_address"] == "Guncel Adres"
    assert response.json()["note"] == "Yeni not"


async def test_edit_allowed_in_confirmed_status(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "confirmed"})

    response = await client.patch(
        f"/orders/{order['id']}", headers=headers, json={"delivery_address": "Confirmed Asamasinda Degisti"}
    )
    assert response.status_code == 200
    assert response.json()["delivery_address"] == "Confirmed Asamasinda Degisti"


async def test_edit_locked_in_preparing_status(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "confirmed"})
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "preparing"})

    response = await client.patch(
        f"/orders/{order['id']}", headers=headers, json={"delivery_address": "Degistirilemez"}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"

    # Adres degismemis olmali.
    order_after = (await client.get(f"/orders/{order['id']}", headers=headers)).json()
    assert order_after["delivery_address"] == "Ilk Adres"
