"""KRITIK: stock_quantity bu fazda hicbir sekilde API'den yazilamamalidir.

stock_quantity, urunun mevcut stok durumunun onbellegidir; gercek stok
hareketleri (giris/cikis) Faz 13'teki StockMovement/stock_service.py'nin
isidir. Bu test dosyasi, ProductUpdateRequest'in stock_quantity alanini hic
tanimlamadigini VE PATCH /products/{id} istegine gonderilen fazladan
stock_quantity alaninin sessizce yok sayildigini (hicbir etkisi olmadigini)
kanitlar. min_stock_level ise bilerek DUZENLENEBILIR — bu iki alanin
birbirinden ayri oldugu da burada dogrulanir.

APP_ENV=test uv run pytest tests/test_products_stock_readonly.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_patch_product_ignores_stock_quantity_field(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/products", headers=headers, json={"name": f"19L Damacana {unique}", "sales_price": "45.50"}
    )
    assert create_response.status_code == 201, create_response.text
    product_id = create_response.json()["id"]
    assert create_response.json()["stock_quantity"] == 0

    # PATCH govdesinde stock_quantity gonderilse bile ProductUpdateRequest
    # bu alani hic taniminda barindirmadigi icin Pydantic tarafindan sessizce
    # atilir (extra alan) — servis katmanina hic ulasmaz.
    patch_response = await client.patch(
        f"/products/{product_id}",
        headers=headers,
        json={"stock_quantity": 999, "name": f"19L Damacana Guncel {unique}"},
    )
    assert patch_response.status_code == 200, patch_response.text
    body = patch_response.json()
    assert body["name"] == f"19L Damacana Guncel {unique}"
    assert body["stock_quantity"] == 0  # DEGISMEDI

    get_response = await client.get(f"/products/{product_id}", headers=headers)
    assert get_response.json()["stock_quantity"] == 0


async def test_patch_product_can_edit_min_stock_level(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Esik Testi {unique}", "sales_price": "10.00", "min_stock_level": 5},
    )
    product_id = create_response.json()["id"]
    assert create_response.json()["min_stock_level"] == 5

    patch_response = await client.patch(
        f"/products/{product_id}", headers=headers, json={"min_stock_level": 20}
    )
    assert patch_response.status_code == 200
    body = patch_response.json()
    assert body["min_stock_level"] == 20
    assert body["stock_quantity"] == 0  # min_stock_level degisti, stock_quantity etkilenmedi


async def test_create_product_request_body_stock_quantity_is_ignored(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    # Olusturma sirasinda da stock_quantity gonderilse bile yok sayilir,
    # her urun 0 ile baslar.
    response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Olusturmada Stok {unique}", "sales_price": "10.00", "stock_quantity": 500},
    )
    assert response.status_code == 201, response.text
    assert response.json()["stock_quantity"] == 0
