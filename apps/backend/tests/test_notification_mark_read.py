"""Faz 22: sahiplik kontrolü — kullanıcı yalnız KENDİ bildirimini okundu
işaretleyebilir; başkasının (başka role hedeflenmiş) bildirimini işaretleyemez.

APP_ENV=test uv run pytest tests/test_notification_mark_read.py -v
"""

import pytest

from tests._delivery_helpers import create_operator, create_order_ready, setup_company
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_mark_own_notification_read(client):
    admin, _slug, unique = await setup_company(client)
    await create_order_ready(client, admin, unique, priority="urgent")

    notifs = (await client.get("/notifications?unread_only=true", headers=admin)).json()
    notif_id = notifs[0]["id"]

    r = await client.patch(f"/notifications/{notif_id}/read", headers=admin)
    assert r.status_code == 200
    assert r.json()["is_read"] is True

    # Artık okunmamışlar arasında yok.
    unread = (await client.get("/notifications?unread_only=true", headers=admin)).json()
    assert notif_id not in [n["id"] for n in unread]


async def test_cannot_mark_other_roles_notification(client):
    admin, slug, unique = await setup_company(client)
    operator_headers = await create_operator(client, admin, slug, unique)
    await create_order_ready(client, admin, unique, priority="urgent")

    # firma_admini'ye hedeflenmiş bildirimin id'sini al.
    admin_notif_id = (await client.get("/notifications", headers=admin)).json()[0]["id"]

    # operator bu (firma_admini) bildirimini göremez → işaretleyemez (404).
    r = await client.patch(f"/notifications/{admin_notif_id}/read", headers=operator_headers)
    assert r.status_code == 404

    # admin'in bildirimi hâlâ okunmamış (operator onu değiştiremedi).
    fresh = (await client.get("/notifications", headers=admin)).json()
    target = next(n for n in fresh if n["id"] == admin_notif_id)
    assert target["is_read"] is False
