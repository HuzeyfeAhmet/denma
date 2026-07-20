"""GET /customers/search — AI icin kritik endpoint.

APP_ENV=test uv run pytest tests/test_customers_search.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_search_finds_customer_by_unnormalized_format(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    await client.post(
        "/customers", headers=headers, json={"full_name": "Aranan Musteri", "phone": "0532 999 88 77"}
    )

    # Kayit sirasinda kullanilandan FARKLI, normalize edilmemis formatta ariyoruz.
    response = await client.get("/customers/search?phone=5329998877", headers=headers)

    assert response.status_code == 200
    assert response.json()["full_name"] == "Aranan Musteri"


async def test_search_not_found_returns_404(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.get("/customers/search?phone=5320000000", headers=headers)

    assert response.status_code == 404


async def test_search_invalid_phone_returns_422(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.get("/customers/search?phone=abc", headers=headers)

    assert response.status_code == 422
