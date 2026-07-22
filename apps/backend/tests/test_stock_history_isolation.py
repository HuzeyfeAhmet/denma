"""Firma A'nin stok hareketi/gecmisi Firma B'ye gorunmemeli, Firma B baska
firmanin urunune stok hareketi kaydedememeli.

APP_ENV=test uv run pytest tests/test_stock_history_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_stock_movements_are_isolated_across_companies(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    product_response = await client.post(
        "/products", headers=headers_a, json={"name": f"Firma A Urunu {unique}", "sales_price": "10.00"}
    )
    product_id = product_response.json()["id"]

    await client.post(
        f"/products/{product_id}/stock-movements", headers=headers_a, json={"movement_type": "in", "quantity": 50}
    )

    # Firma B, Firma A'nin urununu goremez -> 404.
    get_response_b = await client.get(f"/products/{product_id}/stock-movements", headers=headers_b)
    assert get_response_b.status_code == 404

    # Firma B, Firma A'nin urunune stok hareketi kaydedemez -> 404.
    post_response_b = await client.post(
        f"/products/{product_id}/stock-movements", headers=headers_b, json={"movement_type": "in", "quantity": 10}
    )
    assert post_response_b.status_code == 404

    # Firma A'nin stogu Firma B'nin denemesinden ETKILENMEMIS olmali.
    product_get_a = await client.get(f"/products/{product_id}", headers=headers_a)
    assert product_get_a.json()["stock_quantity"] == 50


async def test_own_company_stock_history_returned_correctly(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    product_a = (
        await client.post("/products", headers=headers_a, json={"name": f"A Urun {unique}", "sales_price": "1.00"})
    ).json()
    product_b = (
        await client.post("/products", headers=headers_b, json={"name": f"B Urun {unique}", "sales_price": "1.00"})
    ).json()

    await client.post(
        f"/products/{product_a['id']}/stock-movements", headers=headers_a, json={"movement_type": "in", "quantity": 7}
    )
    await client.post(
        f"/products/{product_b['id']}/stock-movements", headers=headers_b, json={"movement_type": "in", "quantity": 9}
    )

    history_a = await client.get(f"/products/{product_a['id']}/stock-movements", headers=headers_a)
    assert history_a.status_code == 200
    assert len(history_a.json()) == 1
    assert history_a.json()[0]["quantity"] == 7
