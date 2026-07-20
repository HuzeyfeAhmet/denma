"""POST/GET/PATCH /customers — gercek PostgreSQL test veritabanina karsi.

APP_ENV=test uv run pytest tests/test_customers_api.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_create_and_get_customer(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers",
        headers=headers,
        json={
            "full_name": "Ahmet Yilmaz",
            "phone": "0532 123 45 67",
            "address": "Ornek Mah.",
            "neighborhood": "Merkez",
        },
    )

    assert create_response.status_code == 201, create_response.text
    body = create_response.json()
    assert body["phone"] == "+905321234567"  # normalize edilmis halde saklanir
    customer_id = body["id"]

    get_response = await client.get(f"/customers/{customer_id}", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["full_name"] == "Ahmet Yilmaz"


async def test_list_customers_with_name_filter(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    await client.post(
        "/customers", headers=headers, json={"full_name": f"Zeynep {unique}", "phone": "5321111111"}
    )
    await client.post(
        "/customers", headers=headers, json={"full_name": f"Mehmet {unique}", "phone": "5322222222"}
    )

    response = await client.get(f"/customers?name=Zeynep {unique}", headers=headers)

    assert response.status_code == 200
    names = [c["full_name"] for c in response.json()]
    assert names == [f"Zeynep {unique}"]


async def test_create_customer_duplicate_phone_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    first = await client.post(
        "/customers", headers=headers, json={"full_name": "Ilk Musteri", "phone": "5323334455"}
    )
    assert first.status_code == 201, first.text

    second = await client.post(
        "/customers",
        headers=headers,
        # Farkli formatta ama normalize edildiginde AYNI numara.
        json={"full_name": "Ikinci Musteri", "phone": "0532 333 44 55"},
    )

    assert second.status_code == 409
    assert second.json()["error"]["code"] == "CONFLICT"


async def test_patch_customer_updates_fields(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Eski Isim", "phone": "5324445566"}
    )
    customer_id = create_response.json()["id"]

    response = await client.patch(
        f"/customers/{customer_id}",
        headers=headers,
        json={"full_name": "Yeni Isim", "notes": "VIP musteri"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Yeni Isim"
    assert body["notes"] == "VIP musteri"


async def test_deactivate_customer_sets_is_active_false(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Pasiflesecek", "phone": "5325556677"}
    )
    customer_id = create_response.json()["id"]

    response = await client.patch(f"/customers/{customer_id}/deactivate", headers=headers)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
