"""Faz 21: PATCH /orders/{id}/priority sadece order.manage sahiplerine açık.
Teslimatçı (delivery.* izinleri) bir siparişi acil/normal YAPAMAZ (403); operator
(order.manage) yapabilir.

APP_ENV=test uv run pytest tests/test_order_priority_permissions.py -v
"""

import pytest

from tests._delivery_helpers import (
    create_operator,
    create_order_ready,
    create_teslimatci,
    setup_company,
)
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_teslimatci_cannot_change_priority(client):
    admin, slug, unique = await setup_company(client)
    _deliverer_id, deliverer_headers = await create_teslimatci(client, admin, slug, unique)
    order = await create_order_ready(client, admin, unique)

    r = await client.patch(
        f"/orders/{order['id']}/priority",
        headers=deliverer_headers,
        json={"priority": "urgent"},
    )
    assert r.status_code == 403, r.text


async def test_operator_can_change_priority(client):
    admin, slug, unique = await setup_company(client)
    operator_headers = await create_operator(client, admin, slug, unique)
    order = await create_order_ready(client, admin, unique)

    r = await client.patch(
        f"/orders/{order['id']}/priority",
        headers=operator_headers,
        json={"priority": "urgent"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["priority"] == "urgent"
