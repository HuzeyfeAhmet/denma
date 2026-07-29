"""Faz 22: cross-tenant izolasyon — Firma B, Firma A'nın bildirimlerini ne
listeler ne de okundu işaretleyebilir.

APP_ENV=test uv run pytest tests/test_notification_isolation.py -v
"""

import pytest

from tests._delivery_helpers import create_order_ready, setup_company
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_notifications_are_tenant_isolated(client):
    admin_a, _slug_a, unique_a = await setup_company(client)
    admin_b, _slug_b, _unique_b = await setup_company(client)

    # Firma A'da acil sipariş → A'nın firma_admini'sine bildirim.
    await create_order_ready(client, admin_a, unique_a, priority="urgent")

    a_notifs = (await client.get("/notifications", headers=admin_a)).json()
    assert len(a_notifs) >= 1
    a_notif_id = a_notifs[0]["id"]

    # Firma B, A'nın bildirimini listede GÖRMEZ.
    b_notifs = (await client.get("/notifications", headers=admin_b)).json()
    assert a_notif_id not in [n["id"] for n in b_notifs]

    # Firma B'nin okunmamış sayacı, A'nın bildiriminden etkilenmez.
    b_count = (await client.get("/notifications/unread-count", headers=admin_b)).json()
    assert b_count["count"] == 0

    # Firma B, A'nın bildirimini okundu işaretleyemez (404).
    r = await client.patch(f"/notifications/{a_notif_id}/read", headers=admin_b)
    assert r.status_code == 404
