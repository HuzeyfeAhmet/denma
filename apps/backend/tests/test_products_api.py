"""POST/GET/PATCH /products ve /categories — gercek PostgreSQL test veritabanina karsi.

APP_ENV=test uv run pytest tests/test_products_api.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_create_category_and_product(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    category_response = await client.post(
        "/categories", headers=headers, json={"name": f"Damacana {unique}"}
    )
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]

    product_response = await client.post(
        "/products",
        headers=headers,
        json={
            "name": f"19L Damacana {unique}",
            "category_id": category_id,
            "sales_price": "45.50",
            "purchase_price": "30.00",
            "min_stock_level": 10,
        },
    )
    assert product_response.status_code == 201, product_response.text
    body = product_response.json()
    assert body["name"] == f"19L Damacana {unique}"
    assert body["category_id"] == category_id
    assert body["sales_price"] == "45.50"
    assert body["stock_quantity"] == 0  # her urun 0 stokla baslar

    get_response = await client.get(f"/products/{body['id']}", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["name"] == f"19L Damacana {unique}"


async def test_create_product_without_category(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Kategorisiz Urun {unique}", "sales_price": "10.00"},
    )
    assert response.status_code == 201, response.text
    assert response.json()["category_id"] is None


async def test_list_products_with_category_filter(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    category_response = await client.post(
        "/categories", headers=headers, json={"name": f"Tup {unique}"}
    )
    category_id = category_response.json()["id"]

    await client.post(
        "/products",
        headers=headers,
        json={"name": f"12kg Tup {unique}", "category_id": category_id, "sales_price": "500.00"},
    )
    await client.post(
        "/products", headers=headers, json={"name": f"Kategorisiz {unique}", "sales_price": "5.00"}
    )

    response = await client.get(f"/products?category_id={category_id}", headers=headers)
    assert response.status_code == 200
    names = [p["name"] for p in response.json()]
    assert names == [f"12kg Tup {unique}"]


async def test_create_product_duplicate_name_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    first = await client.post(
        "/products", headers=headers, json={"name": f"Ayni Isim {unique}", "sales_price": "1.00"}
    )
    assert first.status_code == 201, first.text

    second = await client.post(
        "/products", headers=headers, json={"name": f"Ayni Isim {unique}", "sales_price": "2.00"}
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "CONFLICT"


async def test_deactivate_product_sets_is_active_false(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/products", headers=headers, json={"name": f"Pasiflesecek {unique}", "sales_price": "1.00"}
    )
    product_id = create_response.json()["id"]

    response = await client.patch(f"/products/{product_id}/deactivate", headers=headers)
    assert response.status_code == 200
    assert response.json()["is_active"] is False


async def test_create_product_with_foreign_category_returns_404(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    category_response = await client.post(
        "/categories", headers=headers_a, json={"name": f"A Kategori {unique}"}
    )
    category_id_a = category_response.json()["id"]

    response = await client.post(
        "/products",
        headers=headers_b,
        json={"name": f"B Urunu {unique}", "category_id": category_id_a, "sales_price": "1.00"},
    )
    assert response.status_code == 404
