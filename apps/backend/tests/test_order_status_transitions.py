"""Durum makinesi — gecerli gecisler calisir, gecersizler 409 verir.

APP_ENV=test uv run pytest tests/test_order_status_transitions.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_order(client, headers, unique, quantity=1, stock=50):
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "Adres"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": stock}
    )
    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": quantity}]},
        )
    ).json()
    return order


async def test_full_happy_path_transitions(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    order_id = order["id"]

    for target in ["preparing", "out_for_delivery", "delivered"]:
        response = await client.patch(
            f"/orders/{order_id}/status", headers=headers, json={"status": target}
        )
        assert response.status_code == 200, f"{target}: {response.text}"
        assert response.json()["status"] == target

    # DELIVERED'a gecince delivered_at otomatik doldu.
    final = (await client.get(f"/orders/{order_id}", headers=headers)).json()
    assert final["delivered_at"] is not None


async def test_invalid_transition_delivered_to_new_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    order_id = order["id"]

    for target in ["preparing", "out_for_delivery", "delivered"]:
        await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": target})

    # DELIVERED terminaldir — NEW'e donulemez.
    response = await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": "new"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_skipping_states_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)

    # ADR-042 esnek akis: NEW -> OUT_FOR_DELIVERY artik GECERLI (hazirlik ops.).
    # Ama NEW -> DELIVERED dogrudan yapilamaz (araya OUT_FOR_DELIVERY girmeli).
    response = await client.patch(
        f"/orders/{order['id']}/status", headers=headers, json={"status": "delivered"}
    )
    assert response.status_code == 409


async def test_new_can_be_cancelled_directly(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)

    response = await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "cancelled"})
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["cancelled_at"] is not None


async def test_cancelled_is_terminal(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "cancelled"})

    response = await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "preparing"})
    assert response.status_code == 409
