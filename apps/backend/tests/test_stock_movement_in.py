"""Giris hareketi (movement_type='in') — stock_quantity artmali,
previous_quantity/new_quantity dogru kaydedilmeli.

APP_ENV=test uv run pytest tests/test_stock_movement_in.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_stock_in_increases_quantity(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Giris Testi {unique}", "sales_price": "10.00"}
    )
    product_id = product_response.json()["id"]
    assert product_response.json()["stock_quantity"] == 0

    movement_response = await client.post(
        f"/products/{product_id}/stock-movements",
        headers=headers,
        json={"movement_type": "in", "quantity": 100, "note": "Ilk mal kabul"},
    )
    assert movement_response.status_code == 201, movement_response.text
    body = movement_response.json()
    assert body["movement_type"] == "in"
    assert body["quantity"] == 100
    assert body["previous_quantity"] == 0
    assert body["new_quantity"] == 100
    assert body["reference_type"] == "manual"
    assert body["reference_id"] is None
    assert body["note"] == "Ilk mal kabul"

    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 100


async def test_reference_type_and_id_cannot_be_injected_from_api(client):
    """Kabul kriteri: dis API'den reference_type/reference_id gonderilse bile
    yok sayilir, her zaman reference_type='manual', reference_id=None olur —
    aksi halde biri sahte bir reference_id ile gecmisi kirletebilirdi (bkz.
    docs/stock-management.md)."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_id = (
        await client.post(
            "/products", headers=headers, json={"name": f"Referans Enjeksiyonu {unique}", "sales_price": "1.00"}
        )
    ).json()["id"]

    fake_order_id = str(uuid.uuid4())
    response = await client.post(
        f"/products/{product_id}/stock-movements",
        headers=headers,
        json={
            "movement_type": "in",
            "quantity": 5,
            "reference_type": "order_fulfillment",
            "reference_id": fake_order_id,
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["reference_type"] == "manual"
    assert body["reference_id"] is None


async def test_multiple_stock_in_movements_accumulate(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Coklu Giris {unique}", "sales_price": "5.00"}
    )
    product_id = product_response.json()["id"]

    first = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 20}
    )
    assert first.json()["previous_quantity"] == 0
    assert first.json()["new_quantity"] == 20

    second = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 30}
    )
    assert second.json()["previous_quantity"] == 20
    assert second.json()["new_quantity"] == 50

    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 50
