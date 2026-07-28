"""Faz 21: PATCH /orders/{id}/priority — NEW/CONFIRMED/PREPARING/OUT_FOR_DELIVERY'de
çalışır; terminal (DELIVERED/CANCELLED) durumlarda 409.

Bu, Faz 14'teki genel edit-lock'tan (NEW/CONFIRMED) bilinçli olarak daha geniştir
(bkz. docs/urgent-order-system.md).

APP_ENV=test uv run pytest tests/test_order_priority_change.py -v
"""

import pytest

from tests._delivery_helpers import advance, create_order_ready, setup_company
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _patch_priority(client, headers, order_id, priority):
    return await client.patch(
        f"/orders/{order_id}/priority", headers=headers, json={"priority": priority}
    )


async def test_priority_change_allowed_in_non_terminal_statuses(client):
    admin, _slug, unique = await setup_company(client)
    order = await create_order_ready(client, admin, unique)
    order_id = order["id"]

    # NEW
    r = await _patch_priority(client, admin, order_id, "urgent")
    assert r.status_code == 200, r.text
    assert r.json()["priority"] == "urgent"

    # CONFIRMED
    await advance(client, admin, order_id, "confirmed")
    r = await _patch_priority(client, admin, order_id, "normal")
    assert r.status_code == 200
    assert r.json()["priority"] == "normal"

    # PREPARING — Faz 14 edit-lock burada adres değişimini engellerdi; öncelik SERBEST.
    await advance(client, admin, order_id, "preparing")
    r = await _patch_priority(client, admin, order_id, "urgent")
    assert r.status_code == 200
    assert r.json()["priority"] == "urgent"

    # OUT_FOR_DELIVERY
    await advance(client, admin, order_id, "out_for_delivery")
    r = await _patch_priority(client, admin, order_id, "normal")
    assert r.status_code == 200
    assert r.json()["priority"] == "normal"


async def test_priority_change_blocked_when_delivered(client):
    admin, _slug, unique = await setup_company(client)
    order = await create_order_ready(client, admin, unique)
    order_id = order["id"]

    await advance(
        client, admin, order_id, "confirmed", "preparing", "out_for_delivery", "delivered"
    )
    r = await _patch_priority(client, admin, order_id, "urgent")
    assert r.status_code == 409, r.text


async def test_priority_change_blocked_when_cancelled(client):
    admin, _slug, unique = await setup_company(client)
    order = await create_order_ready(client, admin, unique)
    order_id = order["id"]

    await advance(client, admin, order_id, "cancelled")
    r = await _patch_priority(client, admin, order_id, "urgent")
    assert r.status_code == 409, r.text
