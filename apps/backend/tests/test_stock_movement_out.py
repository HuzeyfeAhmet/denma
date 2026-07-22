"""Cikis hareketi (movement_type='out') — stock_quantity dogru azalmali.

APP_ENV=test uv run pytest tests/test_stock_movement_out.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_stock_out_decreases_quantity(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Cikis Testi {unique}", "sales_price": "10.00"}
    )
    product_id = product_response.json()["id"]

    await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 100}
    )

    out_response = await client.post(
        f"/products/{product_id}/stock-movements",
        headers=headers,
        json={"movement_type": "out", "quantity": 30, "note": "Sayim duzeltmesi"},
    )
    assert out_response.status_code == 201, out_response.text
    body = out_response.json()
    assert body["movement_type"] == "out"
    assert body["quantity"] == 30
    assert body["previous_quantity"] == 100
    assert body["new_quantity"] == 70

    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 70


async def test_stock_out_to_exact_zero_succeeds(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Sifira Dusme {unique}", "sales_price": "1.00"}
    )
    product_id = product_response.json()["id"]

    await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 10}
    )

    out_response = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "out", "quantity": 10}
    )
    assert out_response.status_code == 201, out_response.text
    assert out_response.json()["new_quantity"] == 0

    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 0
