"""Bir sipariş DELIVERED yapıldığında otomatik gelir kaydı doğru tutarla oluşur.

APP_ENV=test uv run pytest tests/test_finance_order_revenue.py -v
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
            "/customers", headers=headers, json={"full_name": "M", "phone": "5321234567", "address": "A"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "45.50"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 100}
    )
    return headers, customer["id"], product["id"]


async def _deliver(client, headers, order_id):
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        r = await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": s})
        assert r.status_code == 200, r.text


async def test_delivered_order_creates_revenue_entry(client):
    headers, customer_id, product_id = await _setup(client)

    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": 3}]},
        )
    ).json()

    # Teslimattan ONCE finans kaydı yok.
    before = await client.get("/finance/entries", headers=headers)
    assert before.json() == []

    await _deliver(client, headers, order["id"])

    # Teslimattan SONRA tam olarak bir order_revenue kaydı: 3 * 45.50 = 136.50.
    entries = (await client.get("/finance/entries", headers=headers)).json()
    revenue = [e for e in entries if e["category"] == "order_revenue"]
    assert len(revenue) == 1
    entry = revenue[0]
    assert entry["entry_type"] == "income"
    assert entry["amount"] == "136.50"
    assert entry["reference_type"] == "order"
    assert entry["reference_id"] == order["id"]


async def test_non_delivered_order_creates_no_revenue(client):
    headers, customer_id, product_id = await _setup(client)
    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": 1}]},
        )
    ).json()
    # Sadece CONFIRMED'a ilerlet — teslim etme.
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "confirmed"})

    entries = (await client.get("/finance/entries", headers=headers)).json()
    assert [e for e in entries if e["category"] == "order_revenue"] == []


async def test_cancelled_order_creates_no_revenue(client):
    headers, customer_id, product_id = await _setup(client)
    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": 1}]},
        )
    ).json()
    await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": "cancelled"})

    entries = (await client.get("/finance/entries", headers=headers)).json()
    assert [e for e in entries if e["category"] == "order_revenue"] == []
