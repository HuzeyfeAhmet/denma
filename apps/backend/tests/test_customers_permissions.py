"""operator (customer.read+customer.create) vs firma_admini (customer.manage dahil).

APP_ENV=test uv run pytest tests/test_customers_permissions.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_operator_and_login(client, admin_headers, slug, unique):
    create_response = await client.post(
        "/employees",
        headers=admin_headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator Test",
            "role_name": "operator",
        },
    )
    assert create_response.status_code == 201, create_response.text

    login_response = await client.post(
        "/auth/login",
        json={"company_slug": slug, "email": f"operator-{unique}@example.com", "password": "sifre1234"},
    )
    return auth_headers(login_response.json()["access_token"])


async def test_operator_can_view_and_create_but_not_edit_customer(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    operator_headers = await _create_operator_and_login(client, admin_headers, slug, unique)

    create_response = await client.post(
        "/customers",
        headers=operator_headers,
        json={"full_name": "Operatorun Ekledigi", "phone": "5327778899"},
    )
    assert create_response.status_code == 201, create_response.text
    customer_id = create_response.json()["id"]

    list_response = await client.get("/customers", headers=operator_headers)
    assert list_response.status_code == 200

    patch_response = await client.patch(
        f"/customers/{customer_id}",
        headers=operator_headers,
        json={"full_name": "Degistirilmeye Calisiliyor"},
    )
    assert patch_response.status_code == 403

    deactivate_response = await client.patch(
        f"/customers/{customer_id}/deactivate", headers=operator_headers
    )
    assert deactivate_response.status_code == 403


async def test_firma_admini_can_do_full_crud(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Adminin Ekledigi", "phone": "5328889900"}
    )
    assert create_response.status_code == 201
    customer_id = create_response.json()["id"]

    patch_response = await client.patch(
        f"/customers/{customer_id}", headers=headers, json={"full_name": "Guncellendi"}
    )
    assert patch_response.status_code == 200

    deactivate_response = await client.patch(f"/customers/{customer_id}/deactivate", headers=headers)
    assert deactivate_response.status_code == 200
