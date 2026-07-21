"""Abone numarasi atama/kaldirma, SubscriberNumberHistory kaydi.

APP_ENV=test uv run pytest tests/test_subscriber_assignment.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_assign_subscriber_number_to_customer_without_one(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321112233"}
    )
    customer_id = create_response.json()["id"]
    assert create_response.json()["subscriber_number"] is None

    response = await client.patch(
        f"/customers/{customer_id}/subscriber-number",
        headers=headers,
        json={"subscriber_number": "AB-1001"},
    )

    assert response.status_code == 200
    assert response.json()["subscriber_number"] == "AB-1001"

    history_response = await client.get(f"/customers/{customer_id}/subscriber-history", headers=headers)
    history = history_response.json()
    assert len(history) == 1
    assert history[0]["action"] == "assigned"
    assert history[0]["subscriber_number"] == "AB-1001"
    assert history[0]["customer_id"] == customer_id
    assert history[0]["previous_customer_id"] is None


async def test_remove_subscriber_number(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321112244"}
    )
    customer_id = create_response.json()["id"]

    await client.patch(
        f"/customers/{customer_id}/subscriber-number",
        headers=headers,
        json={"subscriber_number": "AB-1002"},
    )

    response = await client.patch(
        f"/customers/{customer_id}/subscriber-number", headers=headers, json={"subscriber_number": None}
    )

    assert response.status_code == 200
    assert response.json()["subscriber_number"] is None

    history_response = await client.get(f"/customers/{customer_id}/subscriber-history", headers=headers)
    history = history_response.json()
    assert [h["action"] for h in history] == ["assigned", "removed"]
    assert history[1]["customer_id"] is None
    assert history[1]["previous_customer_id"] == customer_id


async def test_remove_when_no_subscriber_number_is_noop(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321112255"}
    )
    customer_id = create_response.json()["id"]

    # Govdede subscriber_number alani hic gonderilmiyor - None ile ayni anlama gelir.
    response = await client.patch(f"/customers/{customer_id}/subscriber-number", headers=headers, json={})

    assert response.status_code == 200
    assert response.json()["subscriber_number"] is None

    history_response = await client.get(f"/customers/{customer_id}/subscriber-history", headers=headers)
    assert history_response.json() == []
