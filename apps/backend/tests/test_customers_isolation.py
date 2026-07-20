"""Firma A'nin musterisi Firma B'nin listesinde/aramasinda/detayinda gorunmemeli.

APP_ENV=test uv run pytest tests/test_customers_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_customers_are_isolated_across_companies(client):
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
        "/customers", headers=headers_a, json={"full_name": "Firma A Musterisi", "phone": "5326667788"}
    )
    customer_id = create_response.json()["id"]

    list_response_b = await client.get("/customers", headers=headers_b)
    assert customer_id not in [c["id"] for c in list_response_b.json()]

    get_response_b = await client.get(f"/customers/{customer_id}", headers=headers_b)
    assert get_response_b.status_code == 404

    search_response_b = await client.get("/customers/search?phone=5326667788", headers=headers_b)
    assert search_response_b.status_code == 404

    # Ayni telefon numarasini Firma B kendi musterisi olarak KAYDEDEBILMELI —
    # (company_id, phone) unique constraint'i farkli firmalarda ayni numaraya
    # izin verir (Faz 7'deki (company_id, email) mantigiyla ayni gerekce).
    create_response_b = await client.post(
        "/customers", headers=headers_b, json={"full_name": "Firma B Musterisi", "phone": "0532 666 77 88"}
    )
    assert create_response_b.status_code == 201, create_response_b.text
