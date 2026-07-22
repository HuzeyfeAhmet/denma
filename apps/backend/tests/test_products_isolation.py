"""Firma A'nin urunu/kategorisi Firma B'nin listesinde/detayinda gorunmemeli.

APP_ENV=test uv run pytest tests/test_products_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_products_are_isolated_across_companies(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    create_response = await client.post(
        "/products", headers=headers_a, json={"name": f"Firma A Urunu {unique}", "sales_price": "1.00"}
    )
    product_id = create_response.json()["id"]

    list_response_b = await client.get("/products", headers=headers_b)
    assert product_id not in [p["id"] for p in list_response_b.json()]

    get_response_b = await client.get(f"/products/{product_id}", headers=headers_b)
    assert get_response_b.status_code == 404

    patch_response_b = await client.patch(
        f"/products/{product_id}", headers=headers_b, json={"name": "Calinmaya Calisiliyor"}
    )
    assert patch_response_b.status_code == 404

    deactivate_response_b = await client.patch(
        f"/products/{product_id}/deactivate", headers=headers_b
    )
    assert deactivate_response_b.status_code == 404

    # Ayni isimde urun Firma B kendi urunu olarak KAYDEDEBILMELI — unique
    # constraint (company_id, name) uzerindedir, sadece name uzerinde degil.
    create_response_b = await client.post(
        "/products", headers=headers_b, json={"name": f"Firma A Urunu {unique}", "sales_price": "2.00"}
    )
    assert create_response_b.status_code == 201, create_response_b.text


async def test_categories_are_isolated_across_companies(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    create_response = await client.post(
        "/categories", headers=headers_a, json={"name": f"Firma A Kategori {unique}"}
    )
    category_id = create_response.json()["id"]

    list_response_b = await client.get("/categories", headers=headers_b)
    assert category_id not in [c["id"] for c in list_response_b.json()]

    patch_response_b = await client.patch(
        f"/categories/{category_id}", headers=headers_b, json={"name": "Calinmaya Calisiliyor"}
    )
    assert patch_response_b.status_code == 404


async def test_low_stock_endpoint_is_isolated(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    create_response = await client.post(
        "/products",
        headers=headers_a,
        json={"name": f"Dusuk Stok A {unique}", "sales_price": "1.00", "min_stock_level": 100},
    )
    product_id = create_response.json()["id"]  # stock_quantity=0 <= min_stock_level=100

    low_stock_b = await client.get("/products/low-stock", headers=headers_b)
    assert product_id not in [p["id"] for p in low_stock_b.json()]
