"""KRİTİK: teslimatçının yetki sınırları — başkasının siparişi 403, OUT_FOR_DELIVERY
olmayan kendi siparişi 403, herhangi bir iptal denemesi 403.

APP_ENV=test uv run pytest tests/test_delivery_mark_delivered_forbidden.py -v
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


async def test_cannot_deliver_order_assigned_to_another_deliverer(client):
    admin_headers, slug, unique = await setup_company(client)
    _, d1_headers = await create_teslimatci(client, admin_headers, slug, unique, suffix="a")
    d2_id, _ = await create_teslimatci(client, admin_headers, slug, unique, suffix="b")

    order = await create_order_ready(client, admin_headers, unique)
    # order d2'ye atanir, d1 teslim etmeye calisir.
    await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d2_id}
    )
    await advance(client, admin_headers, order["id"], "confirmed", "preparing", "out_for_delivery")

    response = await client.patch(
        f"/orders/{order['id']}/status", headers=d1_headers, json={"status": "delivered"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


async def test_cannot_deliver_own_order_not_out_for_delivery(client):
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)

    order = await create_order_ready(client, admin_headers, unique)
    await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d_id}
    )
    # Sadece CONFIRMED'a getir (OUT_FOR_DELIVERY degil).
    await advance(client, admin_headers, order["id"], "confirmed")

    response = await client.patch(
        f"/orders/{order['id']}/status", headers=d_headers, json={"status": "delivered"}
    )
    assert response.status_code == 403


async def test_deliverer_cannot_cancel_order(client):
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)

    order = await create_order_ready(client, admin_headers, unique)
    await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d_id}
    )
    await advance(client, admin_headers, order["id"], "confirmed", "preparing", "out_for_delivery")

    # Kendi siparisi + OUT_FOR_DELIVERY ama iptal etmeye calisiyor -> 403 (sadece
    # 'teslim edildi' yapabilir).
    response = await client.patch(
        f"/orders/{order['id']}/status", headers=d_headers, json={"status": "cancelled"}
    )
    assert response.status_code == 403


async def test_deliverer_cannot_advance_intermediate_status(client):
    """Teslimatci kendine atanmis NEW siparisi confirmed yapamaz (durum yonetimi
    firma_admini/operator isi)."""
    admin_headers, slug, unique = await setup_company(client)
    d_id, d_headers = await create_teslimatci(client, admin_headers, slug, unique)

    order = await create_order_ready(client, admin_headers, unique)
    await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": d_id}
    )

    response = await client.patch(
        f"/orders/{order['id']}/status", headers=d_headers, json={"status": "confirmed"}
    )
    assert response.status_code == 403
