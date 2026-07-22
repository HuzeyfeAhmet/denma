"""Firma A'nin siparisi Firma B'ye gorunmemeli/erisilememeli.

APP_ENV=test uv run pytest tests/test_order_isolation.py -v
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
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "Adres"}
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


async def test_orders_are_isolated_across_companies(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    order = await _create_order(client, headers_a, unique)
    order_id = order["id"]

    # Firma B, Firma A'nin siparisini listede goremez.
    list_b = (await client.get("/orders", headers=headers_b)).json()
    assert order_id not in [o["id"] for o in list_b]

    # Detay 404.
    get_b = await client.get(f"/orders/{order_id}", headers=headers_b)
    assert get_b.status_code == 404

    # Durum degistiremez.
    status_b = await client.patch(f"/orders/{order_id}/status", headers=headers_b, json={"status": "confirmed"})
    assert status_b.status_code == 404

    # Duzenleyemez.
    patch_b = await client.patch(f"/orders/{order_id}", headers=headers_b, json={"note": "Calinmaya calisiliyor"})
    assert patch_b.status_code == 404


async def test_cannot_create_order_for_another_companys_customer(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    customer_a = (
        await client.post(
            "/customers", headers=headers_a, json={"full_name": "A Musteri", "phone": "5321234567", "address": "Adres"}
        )
    ).json()
    product_b = (
        await client.post("/products", headers=headers_b, json={"name": f"B Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product_b['id']}/stock-movements", headers=headers_b, json={"movement_type": "in", "quantity": 10}
    )

    # Firma B, Firma A'nin musterisi icin siparis olusturamaz (musteri 404).
    response = await client.post(
        "/orders",
        headers=headers_b,
        json={"customer_id": customer_a["id"], "items": [{"product_id": product_b["id"], "quantity": 1}]},
    )
    assert response.status_code == 404
