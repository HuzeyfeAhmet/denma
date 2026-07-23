"""Teslimatçı atama çalışır; geçersiz (teslimatci olmayan / başka firma) kullanıcıya
atama reddedilir.

APP_ENV=test uv run pytest tests/test_delivery_assignment.py -v
"""

import uuid

import pytest

from tests._delivery_helpers import (
    create_operator,
    create_order_ready,
    create_teslimatci,
    setup_company,
)
from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_assign_valid_teslimatci(client):
    admin_headers, slug, unique = await setup_company(client)
    deliverer_id, _ = await create_teslimatci(client, admin_headers, slug, unique)
    order = await create_order_ready(client, admin_headers, unique)

    response = await client.patch(
        f"/orders/{order['id']}/assign-deliverer",
        headers=admin_headers,
        json={"deliverer_id": deliverer_id},
    )
    assert response.status_code == 200, response.text
    assert response.json()["deliverer_id"] == deliverer_id


async def test_assign_can_happen_while_order_is_new(client):
    """Atama durum geçişinden ayrı — NEW iken bile atanabilir (planlama)."""
    admin_headers, slug, unique = await setup_company(client)
    deliverer_id, _ = await create_teslimatci(client, admin_headers, slug, unique)
    order = await create_order_ready(client, admin_headers, unique)

    assert order["status"] == "new"
    response = await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": deliverer_id}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "new"  # atama durumu degistirmedi


async def test_assign_to_operator_rejected(client):
    admin_headers, slug, unique = await setup_company(client)
    operator_headers = await create_operator(client, admin_headers, slug, unique)
    # operator'un id'sini almak icin /users/me
    operator_id = (await client.get("/users/me", headers=operator_headers)).json()["id"]
    order = await create_order_ready(client, admin_headers, unique)

    response = await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": operator_id}
    )
    assert response.status_code == 422  # teslimatci rolunde degil


async def test_assign_to_other_company_user_rejected(client):
    admin_a, slug_a, unique_a = await setup_company(client)
    admin_b, slug_b, unique_b = await setup_company(client)
    # Firma B'nin teslimatcisi.
    deliverer_b_id, _ = await create_teslimatci(client, admin_b, slug_b, unique_b)

    order_a = await create_order_ready(client, admin_a, unique_a)
    # Firma A, Firma B'nin teslimatcisini atamaya calisir -> tenant scope disinda -> 422.
    response = await client.patch(
        f"/orders/{order_a['id']}/assign-deliverer", headers=admin_a, json={"deliverer_id": deliverer_b_id}
    )
    assert response.status_code == 422


async def test_assign_to_nonexistent_user_rejected(client):
    admin_headers, slug, unique = await setup_company(client)
    order = await create_order_ready(client, admin_headers, unique)
    response = await client.patch(
        f"/orders/{order['id']}/assign-deliverer", headers=admin_headers, json={"deliverer_id": str(uuid.uuid4())}
    )
    assert response.status_code == 422
