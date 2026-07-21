"""Birden fazla musterinin subscriber_number=NULL olabildigi (unique
constraint'in NULL'lari saymadigi — PostgreSQL'in dogal davranisi) dogrulanmasi.

APP_ENV=test uv run pytest tests/test_subscriber_null_uniqueness.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_multiple_customers_can_have_null_subscriber_number(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    responses = [
        await client.post(
            "/customers", headers=headers, json={"full_name": f"Musteri {i}", "phone": f"532666{i:04d}"}
        )
        for i in range(1, 4)
    ]

    for response in responses:
        assert response.status_code == 201, response.text
        assert response.json()["subscriber_number"] is None
