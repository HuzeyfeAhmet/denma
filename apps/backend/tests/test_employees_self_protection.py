"""Kendi kendini pasiflestirme engeli.

APP_ENV=test uv run pytest tests/test_employees_self_protection.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_admin_cannot_deactivate_self(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    me_response = await client.get("/users/me", headers=headers)
    admin_id = me_response.json()["id"]

    response = await client.patch(
        f"/employees/{admin_id}",
        headers=headers,
        json={"is_active": False},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


async def test_admin_can_deactivate_other_employee(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator Test",
            "role_name": "operator",
        },
    )
    employee_id = create_response.json()["id"]

    response = await client.patch(
        f"/employees/{employee_id}",
        headers=headers,
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
