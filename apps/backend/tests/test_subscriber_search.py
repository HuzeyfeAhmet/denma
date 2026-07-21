"""GET /customers/search?subscriber_number=... — oncelik sirasi.

APP_ENV=test uv run pytest tests/test_subscriber_search.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_search_by_subscriber_number_finds_customer(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Abone Musteri", "phone": "5324441100"}
    )
    customer_id = create_response.json()["id"]
    await client.patch(
        f"/customers/{customer_id}/subscriber-number", headers=headers, json={"subscriber_number": "AB-4001"}
    )

    response = await client.get("/customers/search?subscriber_number=AB-4001", headers=headers)

    assert response.status_code == 200
    assert response.json()["id"] == customer_id


async def test_subscriber_number_takes_priority_over_phone(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    await client.post(
        "/customers", headers=headers, json={"full_name": "Telefon Sahibi", "phone": "5324442200"}
    )
    subscriber_owner_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Abone Sahibi", "phone": "5324443300"}
    )
    subscriber_owner_id = subscriber_owner_response.json()["id"]
    await client.patch(
        f"/customers/{subscriber_owner_id}/subscriber-number",
        headers=headers,
        json={"subscriber_number": "AB-4002"},
    )

    # Ikisi birden gonderildi — subscriber_number ONCELIKLI olmali (bkz.
    # docs/subscriber-system.md).
    response = await client.get(
        "/customers/search?phone=5324442200&subscriber_number=AB-4002", headers=headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == subscriber_owner_id


async def test_search_with_neither_parameter_returns_400(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.get("/customers/search", headers=headers)

    assert response.status_code == 400
