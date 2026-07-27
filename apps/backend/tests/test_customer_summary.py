"""GET /customers/{id}/summary — türetilmiş özet (ADR-023 kapatıldı, Faz 19.5).

APP_ENV=test uv run pytest tests/test_customer_summary.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _setup(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "A"}
        )
    ).json()
    p1 = (
        await client.post("/products", headers=headers, json={"name": f"Damacana {unique}", "sales_price": "45.50"})
    ).json()
    p2 = (
        await client.post("/products", headers=headers, json={"name": f"Tup {unique}", "sales_price": "500.00"})
    ).json()
    for p in (p1, p2):
        await client.post(
            f"/products/{p['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 100}
        )
    return headers, customer["id"], p1, p2


async def _order(client, headers, customer_id, product_id, qty):
    return (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": qty}]},
        )
    ).json()


async def test_summary_empty_customer(client):
    headers, customer_id, _, _ = await _setup(client)
    summary = (await client.get(f"/customers/{customer_id}/summary", headers=headers)).json()
    assert summary["customer_id"] == customer_id
    assert summary["total_order_count"] == 0
    assert summary["last_order_date"] is None
    assert summary["favorite_product_name"] is None


async def test_summary_counts_and_favorite(client):
    headers, customer_id, p1, p2 = await _setup(client)
    # p1: toplam 5 adet (2 sipariş), p2: 1 adet -> favori p1.
    await _order(client, headers, customer_id, p1["id"], 2)
    await _order(client, headers, customer_id, p1["id"], 3)
    await _order(client, headers, customer_id, p2["id"], 1)

    summary = (await client.get(f"/customers/{customer_id}/summary", headers=headers)).json()
    assert summary["total_order_count"] == 3
    assert summary["last_order_date"] is not None
    assert summary["favorite_product_name"] == p1["name"]


async def test_summary_tenant_isolated(client):
    headers_a, customer_a, p1, _ = await _setup(client)
    await _order(client, headers_a, customer_a, p1["id"], 1)

    # Firma B, Firma A'nin musterisinin summary'sine erisemez (404).
    unique_b = uuid.uuid4().hex[:8]
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique_b}", admin_email=f"admin-b-{unique_b}@example.com"
    )
    headers_b = auth_headers(tokens_b["access_token"])
    resp = await client.get(f"/customers/{customer_a}/summary", headers=headers_b)
    assert resp.status_code == 404
