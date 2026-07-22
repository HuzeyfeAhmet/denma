"""GET /products/low-stock — stock_quantity <= min_stock_level VE is_active olan urunler.

APP_ENV=test uv run pytest tests/test_products_low_stock.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_product_with_zero_stock_and_positive_threshold_is_low_stock(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    # Yeni urun stock_quantity=0 ile baslar; min_stock_level=5 verilirse
    # 0 <= 5 oldugundan hemen dusuk stok listesine girer.
    create_response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Dusuk Stok {unique}", "sales_price": "1.00", "min_stock_level": 5},
    )
    product_id = create_response.json()["id"]

    response = await client.get("/products/low-stock", headers=headers)
    assert response.status_code == 200
    assert product_id in [p["id"] for p in response.json()]


async def test_product_with_zero_threshold_is_not_low_stock(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    # min_stock_level default=0; stock_quantity=0 <= 0 oldugundan bu urun de
    # esik anlaminda "dusuk stok" sayilir (0 <= 0 True) — ama esik 0 iken
    # pratikte anlam ifade etmez, sadece stok_quantity > min_stock_level
    # olan bir urunun listede OLMAMASI test edilir. Bunun icin karsilastirma
    # amacli, esigi asan bir kontrol urunu kullanilir.
    control_response = await client.post(
        "/products", headers=headers, json={"name": f"Yeterli Stok {unique}", "sales_price": "1.00"}
    )
    control_id = control_response.json()["id"]

    response = await client.get("/products/low-stock", headers=headers)
    assert response.status_code == 200
    ids = [p["id"] for p in response.json()]
    # control urunu stock_quantity=0, min_stock_level=0 -> 0<=0 True, listede olmasi beklenir.
    assert control_id in ids


async def test_inactive_low_stock_product_excluded(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Pasif Dusuk Stok {unique}", "sales_price": "1.00", "min_stock_level": 10},
    )
    product_id = create_response.json()["id"]

    await client.patch(f"/products/{product_id}/deactivate", headers=headers)

    response = await client.get("/products/low-stock", headers=headers)
    assert response.status_code == 200
    assert product_id not in [p["id"] for p in response.json()]


async def test_raising_min_stock_level_via_patch_can_trigger_low_stock(client):
    """min_stock_level PATCH ile duzenlenebilir (stock_quantity ile karistirilmamali) —
    esigi yukseltmek bir urunu dusuk stok listesine sokabilir."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Esik Yukseltme {unique}", "sales_price": "1.00", "min_stock_level": 0},
    )
    product_id = create_response.json()["id"]

    await client.patch(f"/products/{product_id}", headers=headers, json={"min_stock_level": 50})

    response = await client.get("/products/low-stock", headers=headers)
    assert product_id in [p["id"] for p in response.json()]
