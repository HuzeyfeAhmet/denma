"""Faz 22: acil sipariş oluşunca firma_admini VE operator birer bildirim alır;
teslimatçı almaz.

APP_ENV=test uv run pytest tests/test_notification_urgent_order.py -v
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


async def test_urgent_order_notifies_admin_and_operator(client):
    admin, slug, unique = await setup_company(client)
    operator_headers = await create_operator(client, admin, slug, unique)
    _deliverer_id, deliverer_headers = await create_teslimatci(client, admin, slug, unique)

    order = await create_order_ready(client, admin, unique, priority="urgent")

    # firma_admini bildirimi görür.
    admin_notifs = (await client.get("/notifications", headers=admin)).json()
    admin_urgent = [n for n in admin_notifs if n["notification_type"] == "order_urgent"]
    assert len(admin_urgent) == 1
    assert admin_urgent[0]["reference_type"] == "order"
    assert admin_urgent[0]["reference_id"] == order["id"]
    assert admin_urgent[0]["is_read"] is False

    # operator da görür (ayrı kayıt).
    op_notifs = (await client.get("/notifications", headers=operator_headers)).json()
    assert any(n["notification_type"] == "order_urgent" for n in op_notifs)

    # teslimatçı hedeflenmedi → görmez.
    deliverer_notifs = (await client.get("/notifications", headers=deliverer_headers)).json()
    assert all(n["notification_type"] != "order_urgent" for n in deliverer_notifs)


async def test_normal_order_creates_no_notification(client):
    admin, _slug, unique = await setup_company(client)
    await create_order_ready(client, admin, unique, priority="normal")

    notifs = (await client.get("/notifications", headers=admin)).json()
    assert all(n["notification_type"] != "order_urgent" for n in notifs)


async def test_change_priority_to_urgent_notifies(client):
    admin, _slug, unique = await setup_company(client)
    order = await create_order_ready(client, admin, unique, priority="normal")

    # NORMAL → URGENT geçişi bildirim üretir.
    r = await client.patch(
        f"/orders/{order['id']}/priority", headers=admin, json={"priority": "urgent"}
    )
    assert r.status_code == 200

    notifs = (await client.get("/notifications?unread_only=true", headers=admin)).json()
    urgent = [n for n in notifs if n["notification_type"] == "order_urgent"]
    assert len(urgent) == 1
    assert urgent[0]["reference_id"] == order["id"]
