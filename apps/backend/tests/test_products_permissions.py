"""operator (product.read) vs firma_admini (product.manage dahil).

Faz 6 seed data'sinda operator icin hatali "product.view" duruyordu; bu
migration (ac2e0d37d232) ile "product.read" olarak duzeltildi (bkz.
docs/product-management.md). Bu testler duzeltmenin dogru uygulandigini
kanitlar: operator gorebilir ama duzenleyemez/olusturamaz/pasiflestiremez.

APP_ENV=test uv run pytest tests/test_products_permissions.py -v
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


async def test_operator_can_read_but_not_manage_products(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    product_response = await client.post(
        "/products", headers=admin_headers, json={"name": f"Admin Urunu {unique}", "sales_price": "1.00"}
    )
    product_id = product_response.json()["id"]

    operator_headers = await _create_operator_and_login(client, admin_headers, slug, unique)

    list_response = await client.get("/products", headers=operator_headers)
    assert list_response.status_code == 200

    get_response = await client.get(f"/products/{product_id}", headers=operator_headers)
    assert get_response.status_code == 200

    low_stock_response = await client.get("/products/low-stock", headers=operator_headers)
    assert low_stock_response.status_code == 200

    create_response = await client.post(
        "/products", headers=operator_headers, json={"name": f"Operator Urunu {unique}", "sales_price": "1.00"}
    )
    assert create_response.status_code == 403

    patch_response = await client.patch(
        f"/products/{product_id}", headers=operator_headers, json={"name": "Degistirilmeye Calisiliyor"}
    )
    assert patch_response.status_code == 403

    deactivate_response = await client.patch(
        f"/products/{product_id}/deactivate", headers=operator_headers
    )
    assert deactivate_response.status_code == 403


async def test_operator_cannot_manage_categories(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    operator_headers = await _create_operator_and_login(client, admin_headers, slug, unique)

    create_response = await client.post(
        "/categories", headers=operator_headers, json={"name": f"Operator Kategori {unique}"}
    )
    assert create_response.status_code == 403

    list_response = await client.get("/categories", headers=operator_headers)
    assert list_response.status_code == 403


async def test_firma_admini_can_do_full_crud(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    category_response = await client.post(
        "/categories", headers=headers, json={"name": f"Admin Kategori {unique}"}
    )
    assert category_response.status_code == 201

    create_response = await client.post(
        "/products", headers=headers, json={"name": f"Admin CRUD Urunu {unique}", "sales_price": "1.00"}
    )
    assert create_response.status_code == 201
    product_id = create_response.json()["id"]

    patch_response = await client.patch(
        f"/products/{product_id}", headers=headers, json={"name": "Guncellendi"}
    )
    assert patch_response.status_code == 200

    deactivate_response = await client.patch(f"/products/{product_id}/deactivate", headers=headers)
    assert deactivate_response.status_code == 200
