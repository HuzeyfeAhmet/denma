"""Faz 8'deki cross-tenant izolasyon testinin /employees icin tekrari.

APP_ENV=test uv run pytest tests/test_employees_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_employees_are_isolated_across_companies(client):
    unique = uuid.uuid4().hex[:8]
    email_a = f"admin-a-{unique}@example.com"
    email_b = f"admin-b-{unique}@example.com"
    employee_a_email = f"calisan-a-{unique}@example.com"

    tokens_a = await register_company(client, company_name=f"Firma A {unique}", admin_email=email_a)
    tokens_b = await register_company(client, company_name=f"Firma B {unique}", admin_email=email_b)

    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    await client.post(
        "/employees",
        headers=headers_a,
        json={
            "email": employee_a_email,
            "password": "sifre1234",
            "full_name": "Calisan A",
            "role_name": "operator",
        },
    )

    response_a = await client.get("/employees", headers=headers_a)
    response_b = await client.get("/employees", headers=headers_b)

    emails_a = {u["email"] for u in response_a.json()}
    emails_b = {u["email"] for u in response_b.json()}

    # Firma A kendi admin'ini ve kendi calisanini gormeli, Firma B'yi GORMEMELI.
    assert email_a in emails_a
    assert employee_a_email in emails_a
    assert email_b not in emails_a

    # Firma B, Firma A'nin calisanini GORMEMELI.
    assert employee_a_email not in emails_b

    # Firma B, Firma A'nin calisaninin ID'sini bilse bile GET /employees/{id}
    # ile goremez (apply_tenant_scope filtresi id'yi de kapsar).
    employee_a_id = next(u["id"] for u in response_a.json() if u["email"] == employee_a_email)
    cross_response = await client.get(f"/employees/{employee_a_id}", headers=headers_b)
    assert cross_response.status_code == 404
