"""Regresyon: firma_admini/operator'ün mevcut order.manage yetkisi Faz 19
değişikliğinden ETKİLENMEZ — tüm durum geçişlerini hâlâ yapabilirler.

APP_ENV=test uv run pytest tests/test_delivery_admin_still_works.py -v
"""

import pytest

from tests._delivery_helpers import (
    create_operator,
    create_order_ready,
    setup_company,
)
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_firma_admini_full_transitions_and_cancel(client):
    admin_headers, slug, unique = await setup_company(client)

    order = await create_order_ready(client, admin_headers, unique)
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        r = await client.patch(f"/orders/{order['id']}/status", headers=admin_headers, json={"status": s})
        assert r.status_code == 200, f"{s}: {r.text}"

    # Ayri bir siparisi iptal edebilir.
    order2 = await create_order_ready(client, admin_headers, unique)
    cancel = await client.patch(f"/orders/{order2['id']}/status", headers=admin_headers, json={"status": "cancelled"})
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"


async def test_operator_full_transitions(client):
    admin_headers, slug, unique = await setup_company(client)
    operator_headers = await create_operator(client, admin_headers, slug, unique)

    order = await create_order_ready(client, admin_headers, unique)
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        r = await client.patch(f"/orders/{order['id']}/status", headers=operator_headers, json={"status": s})
        assert r.status_code == 200, f"{s}: {r.text}"


async def test_admin_can_assign_and_deliver_without_deliverer_restriction(client):
    """firma_admini teslimatci sahiplik kisitina tabi DEGIL — atanmamis bir
    siparisi bile teslim edebilir (order.manage kapsamli)."""
    admin_headers, slug, unique = await setup_company(client)
    order = await create_order_ready(client, admin_headers, unique)
    # Teslimatci atanmadan admin dogrudan surecin sonuna kadar goturur.
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        r = await client.patch(f"/orders/{order['id']}/status", headers=admin_headers, json={"status": s})
        assert r.status_code == 200
