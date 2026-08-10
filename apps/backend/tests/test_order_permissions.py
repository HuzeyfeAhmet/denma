"""operator TAM siparis yetkisine sahip (order.create/read/manage) — proje
tanimindaki "Operator: sadece siparis yonetebilir" uyarinca.

APP_ENV=test uv run pytest tests/test_order_permissions.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_operator_and_login(client, admin_headers, slug, unique):
    create_response = await client.post(
        "/employees",
        headers=admin_headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator Test",
            "role_name": "operator",
        },
    )
    assert create_response.status_code == 201, create_response.text
    login_response = await client.post(
        "/auth/login",
        json={"company_slug": slug, "email": f"operator-{unique}@example.com", "password": "sifre1234"},
    )
    return auth_headers(login_response.json()["access_token"])


async def test_operator_has_full_order_lifecycle_access(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    # Kurulum admin ile (musteri + stoklu urun).
    customer = (
        await client.post(
            "/customers", headers=admin_headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "Adres"}
        )
    ).json()
    product = (
        await client.post("/products", headers=admin_headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=admin_headers, json={"movement_type": "in", "quantity": 50}
    )

    operator_headers = await _create_operator_and_login(client, admin_headers, slug, unique)

    # order.create
    create_response = await client.post(
        "/orders",
        headers=operator_headers,
        json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 2}]},
    )
    assert create_response.status_code == 201, create_response.text
    order_id = create_response.json()["id"]

    # order.read
    assert (await client.get("/orders", headers=operator_headers)).status_code == 200
    assert (await client.get(f"/orders/{order_id}", headers=operator_headers)).status_code == 200

    # order.manage (duzenleme) — ADR-042: yalniz NEW duzenlenebilir, bu yuzden
    # durum gecisinden ONCE.
    patch_response = await client.patch(
        f"/orders/{order_id}", headers=operator_headers, json={"note": "Operator notu"}
    )
    assert patch_response.status_code == 200

    # order.manage (durum gecisi)
    status_response = await client.patch(
        f"/orders/{order_id}/status", headers=operator_headers, json={"status": "preparing"}
    )
    assert status_response.status_code == 200
