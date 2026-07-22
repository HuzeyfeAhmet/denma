"""sales_price/purchase_price Numeric(10,2)/Decimal olarak saklanir, Float
yuvarlama hatalarina yer verilmez (bkz. docs/architecture-decisions.md,
"Para Alanlari Icin Numeric/Decimal Kullanimi" ADR'i).

APP_ENV=test uv run pytest tests/test_products_price_precision.py -v
"""

import uuid
from decimal import Decimal

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_price_kept_as_exact_decimal_string(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    # Float ile 0.1 + 0.2 != 0.3 gibi klasik yuvarlama hatalarina yol acan
    # bir deger kasitli secildi: Decimal("19.99") tam olarak temsil edilebilir
    # olmali, Float uzerinden gec(mem)eli.
    response = await client.post(
        "/products",
        headers=headers,
        json={"name": f"Hassas Fiyat {unique}", "sales_price": "19.99", "purchase_price": "12.34"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["sales_price"] == "19.99"
    assert body["purchase_price"] == "12.34"
    assert Decimal(body["sales_price"]) == Decimal("19.99")


async def test_price_accumulation_does_not_drift(client):
    """Bir sepette 3 adet 0.10 TL'lik urun toplaminin tam 0.30 TL cikmasi
    beklenir — Float kullanilsaydi bu tam esitlik garanti olmazdi."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/products", headers=headers, json={"name": f"Kurus Testi {unique}", "sales_price": "0.10"}
    )
    price = Decimal(response.json()["sales_price"])
    total = price + price + price
    assert total == Decimal("0.30")


async def test_negative_sales_price_rejected(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/products", headers=headers, json={"name": f"Negatif Fiyat {unique}", "sales_price": "-1.00"}
    )
    assert response.status_code == 422


async def test_price_rounds_to_two_decimal_places(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/products", headers=headers, json={"name": f"Yuvarlama {unique}", "sales_price": "10.005"}
    )
    assert response.status_code == 201, response.text
    # Numeric(10,2) sutunu veritabani seviyesinde 2 ondalik hanesine yuvarlar.
    assert response.json()["sales_price"] in ("10.00", "10.01")
