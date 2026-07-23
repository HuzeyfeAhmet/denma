"""Cross-tenant izolasyon: teslimatçı başka firmanın siparişine hiçbir şekilde
erişemez (ne görür ne teslim eder).

APP_ENV=test uv run pytest tests/test_delivery_isolation.py -v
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


async def test_deliverer_cannot_access_other_company_order(client):
    admin_a, slug_a, unique_a = await setup_company(client)
    admin_b, slug_b, unique_b = await setup_company(client)

    # Firma A: bir siparis, A'nin teslimatcisina atanmis, OUT_FOR_DELIVERY.
    da_id, _ = await create_teslimatci(client, admin_a, slug_a, unique_a)
    order_a = await create_order_ready(client, admin_a, unique_a)
    await client.patch(
        f"/orders/{order_a['id']}/assign-deliverer", headers=admin_a, json={"deliverer_id": da_id}
    )
    await advance(client, admin_a, order_a["id"], "confirmed", "preparing", "out_for_delivery")

    # Firma B'nin teslimatcisi.
    _, db_headers = await create_teslimatci(client, admin_b, slug_b, unique_b)

    # B'nin teslimatcisi A'nin siparisini teslim etmeye calisir -> tenant scope
    # disinda -> 404 (siparis B'nin kapsaminda gorunmez).
    deliver = await client.patch(
        f"/orders/{order_a['id']}/status", headers=db_headers, json={"status": "delivered"}
    )
    assert deliver.status_code == 404

    # B'nin teslimatcisinin my-deliveries listesi A'nin siparisini icermez.
    listing = (await client.get("/orders/my-deliveries", headers=db_headers)).json()
    assert order_a["id"] not in [o["id"] for o in listing]
    assert listing == []
