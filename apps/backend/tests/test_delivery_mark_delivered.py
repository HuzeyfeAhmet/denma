"""Teslimatçı kendine atanan OUT_FOR_DELIVERY siparişini DELIVERED yapabilir; bu
Faz 17'nin otomatik gelir kaydını da tetikler (regresyon zinciri).

APP_ENV=test uv run pytest tests/test_delivery_mark_delivered.py -v
"""

import pytest

from tests._delivery_helpers import (
    advance,
    create_order_ready,
    create_teslimatci,
    setup_company,
)
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_deliverer_can_mark_own_out_for_delivery_as_delivered(client):
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)
    order = await create_order_ready(client, admin_headers, unique, quantity=2)  # 2 * 45.50 = 91.00

    await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d_id}
    )
    await advance(client, admin_headers, order["id"], "confirmed", "preparing", "out_for_delivery")

    # Teslimatci teslim eder.
    response = await client.patch(
        f"/orders/{order['id']}/status", headers=d_headers, json={"status": "delivered"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "delivered"
    assert response.json()["delivered_at"] is not None


async def test_deliverer_delivery_triggers_finance_revenue(client):
    """Regresyon zinciri: teslimatci teslim edince Faz 17 otomatik gelir kaydi
    da olusmali (created_by = teslimatci)."""
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)
    order = await create_order_ready(client, admin_headers, unique, quantity=3)  # 136.50

    await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d_id}
    )
    await advance(client, admin_headers, order["id"], "confirmed", "preparing", "out_for_delivery")
    await client.patch(f"/orders/{order['id']}/status", headers=d_headers, json={"status": "delivered"})

    # Admin finans kayitlarina bakar (teslimatci finans goremez, o yuzden admin).
    entries = (await client.get("/finance/entries", headers=admin_headers)).json()
    revenue = [e for e in entries if e["category"] == "order_revenue"]
    assert len(revenue) == 1
    assert revenue[0]["amount"] == "136.50"
    assert revenue[0]["reference_id"] == order["id"]
