"""Gün sonu raporu bilinen veriyle doğru hesaplar; finans rakamları Faz 17'nin
get_finance_summary'siyle tutarlı.

APP_ENV=test uv run pytest tests/test_daily_report_generation.py -v
"""

import uuid
from datetime import datetime, timezone

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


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


async def _order(client, headers, customer_id, product_id, qty):
    return (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": qty}]},
        )
    ).json()


async def _advance(client, headers, order_id, *targets):
    for t in targets:
        r = await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": t})
        assert r.status_code == 200, r.text


async def test_report_computes_counts_finance_and_stock(client):
    headers, customer_id, product_id = await _setup(client)

    o1 = await _order(client, headers, customer_id, product_id, 2)  # teslim -> 100.00 ciro
    o2 = await _order(client, headers, customer_id, product_id, 1)  # iptal
    await _order(client, headers, customer_id, product_id, 1)  # NEW kalir
    await _advance(client, headers, o1["id"], "confirmed", "preparing", "out_for_delivery", "delivered")
    await _advance(client, headers, o2["id"], "cancelled")

    # Manuel gider.
    await client.post(
        "/finance/entries",
        headers=headers,
        json={"entry_type": "expense", "category": "fuel", "amount": "40.00"},
    )

    report = (await client.post("/reports/daily", headers=headers)).json()

    assert report["report_date"] == _today()
    assert report["total_order_count"] == 3
    assert report["delivered_order_count"] == 1
    assert report["cancelled_order_count"] == 1
    assert report["total_sales"] == "100.00"
    assert report["total_income"] == "100.00"
    assert report["total_expense"] == "40.00"
    assert report["net"] == "60.00"

    # Stok snapshot urunu iceriyor.
    snap = report["remaining_stock_snapshot"]
    assert len(snap) == 1
    assert snap[0]["product_id"] == product_id
    assert snap[0]["product_name"].startswith("Urun")

    assert report["generated_at"] is not None
    assert report["generated_by_user_id"] is not None


async def test_report_finance_matches_get_finance_summary(client):
    """Rapor finans rakamları, Faz 17 get_finance_summary'nin AYNI gün için
    döndürdüğüyle birebir aynı olmalı (mantık kopyalanmadı, tekrar kullanıldı)."""
    headers, customer_id, product_id = await _setup(client)
    o = await _order(client, headers, customer_id, product_id, 3)  # 150.00
    await _advance(client, headers, o["id"], "confirmed", "preparing", "out_for_delivery", "delivered")
    await client.post(
        "/finance/entries", headers=headers, json={"entry_type": "income", "category": "manual_income", "amount": "25.00"}
    )

    today = _today()
    report = (await client.post("/reports/daily", headers=headers)).json()
    summary = (await client.get(f"/finance/summary?date_from={today}&date_to={today}", headers=headers)).json()

    assert report["total_sales"] == summary["total_sales"]
    assert report["total_income"] == summary["total_income"]
    assert report["total_expense"] == summary["total_expense"]
    assert report["net"] == summary["net"]
