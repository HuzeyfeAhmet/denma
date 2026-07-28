"""Faz 21: PATCH /orders/{id}/priority cross-tenant izolasyonu — Firma B, Firma
A'nın siparişinin önceliğini değiştiremez (404, sipariş görünmez).

APP_ENV=test uv run pytest tests/test_order_priority_isolation.py -v
"""

import pytest

from tests._delivery_helpers import create_order_ready, setup_company
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_priority_change_is_tenant_isolated(client):
    admin_a, _slug_a, unique_a = await setup_company(client)
    admin_b, _slug_b, _unique_b = await setup_company(client)

    order = await create_order_ready(client, admin_a, unique_a)

    # Firma B, Firma A'nın siparişini "acil" yapmaya çalışır → 404.
    r = await client.patch(
        f"/orders/{order['id']}/priority", headers=admin_b, json={"priority": "urgent"}
    )
    assert r.status_code == 404, r.text

    # Firma A'da öncelik hâlâ değişmemiş (normal).
    fresh = (await client.get(f"/orders/{order['id']}", headers=admin_a)).json()
    assert fresh["priority"] == "normal"
