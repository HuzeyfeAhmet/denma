"""Dashboard cross-tenant izolasyon — Firma A'nın rakamları Firma B'yi etkilemez.

APP_ENV=test uv run pytest tests/test_dashboard_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _setup(client, label):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"{label} {unique}", admin_email=f"admin-{label}-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "M", "phone": "5321234567", "address": "A"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"P {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 100}
    )
    return headers, customer["id"], product["id"]


async def test_dashboard_is_tenant_isolated(client):
    headers_a, customer_a, product_a = await _setup(client, "A")
    headers_b, _, _ = await _setup(client, "B")

    # Firma A: bir siparis olustur + teslim et (ciro + delivered).
    order = (
        await client.post(
            "/orders",
            headers=headers_a,
            json={"customer_id": customer_a, "items": [{"product_id": product_a, "quantity": 2}]},
        )
    ).json()
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        await client.patch(f"/orders/{order['id']}/status", headers=headers_a, json={"status": s})

    # Firma A dolu rakamlar gorur.
    summary_a = (await client.get("/dashboard/summary", headers=headers_a)).json()
    assert summary_a["todays_order_count"] == 1
    assert summary_a["todays_delivered_count"] == 1
    assert summary_a["todays_revenue"] == "20.00"

    # Firma B hicbir sey gormez — A'nin verisi B'ye sizmaz.
    summary_b = (await client.get("/dashboard/summary", headers=headers_b)).json()
    assert summary_b["todays_order_count"] == 0
    assert summary_b["todays_delivered_count"] == 0
    assert summary_b["todays_revenue"] == "0.00"
    assert summary_b["pending_order_count"] == 0
    assert summary_b["active_deliveries_count"] == 0
    assert summary_b["low_stock_products"] == []
