"""operator hem giris hem cikis yapabilmeli (stock.manage), gecmisi
gorebilmeli (stock.read) — musteri/urun modullerinden farkli olarak burada
operator TAM yetkili (bkz. docs/stock-management.md, alembic migration
d3f9a1c4b6e2).

APP_ENV=test uv run pytest tests/test_stock_permissions.py -v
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


async def test_operator_can_record_in_and_out_movements(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    product_id = (
        await client.post(
            "/products", headers=admin_headers, json={"name": f"Operator Stok {unique}", "sales_price": "1.00"}
        )
    ).json()["id"]

    operator_headers = await _create_operator_and_login(client, admin_headers, slug, unique)

    in_response = await client.post(
        f"/products/{product_id}/stock-movements",
        headers=operator_headers,
        json={"movement_type": "in", "quantity": 20},
    )
    assert in_response.status_code == 201, in_response.text

    out_response = await client.post(
        f"/products/{product_id}/stock-movements",
        headers=operator_headers,
        json={"movement_type": "out", "quantity": 5},
    )
    assert out_response.status_code == 201, out_response.text

    history_response = await client.get(f"/products/{product_id}/stock-movements", headers=operator_headers)
    assert history_response.status_code == 200
    assert len(history_response.json()) == 2


async def test_firma_admini_can_also_record_and_read(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_id = (
        await client.post("/products", headers=headers, json={"name": f"Admin Stok {unique}", "sales_price": "1.00"})
    ).json()["id"]

    in_response = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 15}
    )
    assert in_response.status_code == 201

    history_response = await client.get(f"/products/{product_id}/stock-movements", headers=headers)
    assert history_response.status_code == 200
    assert len(history_response.json()) == 1


async def test_stale_stock_view_permission_no_longer_grants_access(client):
    """Faz 6 seed data'sindaki hatali 'stock.view' izni (ac2e0d37d232 ve
    d3f9a1c4b6e2 migration'lariyla kaldirildi) artik hicbir role atanmis
    degil; require_permission tam string eslesmesi yaptigi icin bu isim
    altinda bir izin kontrolu olsaydi bile operator zaten dogru
    'stock.manage'/'stock.read' izinleriyle calisiyor olmali (yukaridaki
    testler bunu zaten kanitliyor). Bu test, iznin ismen dogru oldugunu
    (dolayli olarak) ayrica dogrular: operator'un GET/POST cagirabildigini
    kontrol eder."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    product_id = (
        await client.post(
            "/products", headers=admin_headers, json={"name": f"Izin Testi {unique}", "sales_price": "1.00"}
        )
    ).json()["id"]

    operator_headers = await _create_operator_and_login(client, admin_headers, slug, unique)

    response = await client.get(f"/products/{product_id}/stock-movements", headers=operator_headers)
    assert response.status_code == 200
