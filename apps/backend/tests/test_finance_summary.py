"""total_income / total_expense / total_sales / net doğru hesaplanır, tarih
filtresi çalışır.

APP_ENV=test uv run pytest tests/test_finance_summary.py -v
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
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "50.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 100}
    )
    return headers, customer["id"], product["id"]


async def test_summary_income_expense_sales_net(client):
    headers, customer_id, product_id = await _setup(client)

    # Otomatik satis geliri: 2 * 50.00 = 100.00 (order_revenue)
    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": 2}]},
        )
    ).json()
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": s})

    # Manuel gelir (satis DISI): 30.00
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "income", "category": "manual_income", "amount": "30.00"},
    )
    # Manuel gider: 40.00
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "40.00"},
    )

    summary = (await client.get("/finance/summary", headers=headers)).json()
    # total_income = order_revenue(100) + manual_income(30) = 130.00
    assert summary["total_income"] == "130.00"
    # total_sales = SADECE order_revenue = 100.00
    assert summary["total_sales"] == "100.00"
    assert summary["total_expense"] == "40.00"
    # net = income - expense = 130 - 40 = 90.00
    assert summary["net"] == "90.00"


async def test_summary_date_filter_excludes_out_of_range(client):
    headers = await _setup(client)
    headers = headers[0]

    # Gecmis tarihli gider.
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "999.00", "entry_date": "2020-01-01"},
    )
    # Bugunku gelir.
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "income", "category": "manual_income", "amount": "10.00"},
    )

    # 2025-01-01'den itibaren filtrele -> 2020 gideri haric.
    summary = (await client.get("/finance/summary?date_from=2025-01-01", headers=headers)).json()
    assert summary["total_expense"] == "0.00"
    assert summary["total_income"] == "10.00"

    # Filtresiz -> 2020 gideri dahil.
    full = (await client.get("/finance/summary", headers=headers)).json()
    assert full["total_expense"] == "999.00"


async def test_empty_summary_is_zero(client):
    headers, _, _ = await _setup(client)
    summary = (await client.get("/finance/summary", headers=headers)).json()
    assert summary == {
        "total_income": "0.00",
        "total_expense": "0.00",
        "total_sales": "0.00",
        "net": "0.00",
    }
