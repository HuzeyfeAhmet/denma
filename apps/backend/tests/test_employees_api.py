"""POST/GET /employees — gercek PostgreSQL test veritabanina karsi.

APP_ENV=test uv run pytest tests/test_employees_api.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_create_employee_company_id_comes_from_current_user(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    company_response = await client.get("/companies/me", headers=headers)
    company_id = company_response.json()["id"]

    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator Test",
            "phone": None,
            "role_name": "operator",
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == f"operator-{unique}@example.com"
    assert body["role_name"] == "operator"
    # EmployeeCreateRequest'te company_id alani YOK; yine de dogru firmaya
    # atandi cunku her zaman current_user'dan alinir.
    assert body["company_id"] == company_id


async def test_create_employee_cannot_assign_firma_admini_role(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"wannabe-admin-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Wannabe Admin",
            "role_name": "firma_admini",
        },
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


async def test_create_employee_cannot_assign_super_admin_role(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"wannabe-super-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Wannabe Super",
            "role_name": "super_admin",
        },
    )

    assert response.status_code == 403


async def test_list_employees_includes_admin_and_created_employee(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"teslimatci-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Teslimatci Test",
            "role_name": "teslimatci",
        },
    )

    response = await client.get("/employees", headers=headers)

    assert response.status_code == 200
    emails = {u["email"] for u in response.json()}
    assert f"admin-{unique}@example.com" in emails
    assert f"teslimatci-{unique}@example.com" in emails


async def test_operator_without_employee_manage_permission_is_forbidden(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])

    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    create_response = await client.post(
        "/employees",
        headers=admin_headers,
        json={
            "email": f"operator2-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator 2",
            "role_name": "operator",
        },
    )
    employee_id = create_response.json()["id"]

    login_response = await client.post(
        "/auth/login",
        json={
            "company_slug": slug,
            "email": f"operator2-{unique}@example.com",
            "password": "sifre1234",
        },
    )
    operator_headers = auth_headers(login_response.json()["access_token"])

    # Operator rolunun 'employee.manage' izni yok (Faz 6 seed data) — kendi
    # kaydini bile bu endpoint'ten goremez.
    response = await client.get(f"/employees/{employee_id}", headers=operator_headers)

    assert response.status_code == 403
