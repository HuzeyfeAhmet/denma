"""Mevcut stoktan fazla cikis denenirse 409, stock_quantity DEGISMEMELI
(transaction geri alinmis olmali).

APP_ENV=test uv run pytest tests/test_stock_insufficient.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_stock_out_more_than_available_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Yetersiz Stok {unique}", "sales_price": "10.00"}
    )
    product_id = product_response.json()["id"]

    await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 10}
    )

    out_response = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "out", "quantity": 11}
    )
    assert out_response.status_code == 409
    assert out_response.json()["error"]["code"] == "CONFLICT"

    # stock_quantity DEGISMEMIS olmali — reddedilen islem hicbir iz birakmaz.
    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 10

    # Reddedilen denemenin bir StockMovement kaydi OLUSTURMADIGI da kanitlanir.
    history = await client.get(f"/products/{product_id}/stock-movements", headers=headers)
    assert len(history.json()) == 1  # sadece basarili "in" hareketi


async def test_stock_out_from_zero_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Sifirdan Cikis {unique}", "sales_price": "1.00"}
    )
    product_id = product_response.json()["id"]  # stock_quantity=0

    out_response = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "out", "quantity": 1}
    )
    assert out_response.status_code == 409

    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 0
