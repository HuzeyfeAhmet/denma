"""force_reassign=false -> 409, force_reassign=true -> devir + iki history kaydi.

APP_ENV=test uv run pytest tests/test_subscriber_reassignment.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_customer(client, headers, full_name, phone):
    response = await client.post("/customers", headers=headers, json={"full_name": full_name, "phone": phone})
    return response.json()["id"]


async def test_reassign_without_force_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    old_id = await _create_customer(client, headers, "Eski Sakin", "5323334411")
    new_id = await _create_customer(client, headers, "Yeni Sakin", "5323334422")

    await client.patch(
        f"/customers/{old_id}/subscriber-number", headers=headers, json={"subscriber_number": "AB-2001"}
    )

    response = await client.patch(
        f"/customers/{new_id}/subscriber-number",
        headers=headers,
        json={"subscriber_number": "AB-2001", "force_reassign": False},
    )

    assert response.status_code == 409
    assert "Eski Sakin" in response.json()["error"]["message"]


async def test_reassign_with_force_transfers_and_records_both_histories(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    old_id = await _create_customer(client, headers, "Eski Sakin", "5323335511")
    new_id = await _create_customer(client, headers, "Yeni Sakin", "5323335522")

    await client.patch(
        f"/customers/{old_id}/subscriber-number", headers=headers, json={"subscriber_number": "AB-3001"}
    )

    response = await client.patch(
        f"/customers/{new_id}/subscriber-number",
        headers=headers,
        json={"subscriber_number": "AB-3001", "force_reassign": True},
    )

    assert response.status_code == 200, response.text
    assert response.json()["subscriber_number"] == "AB-3001"

    old_customer_check = await client.get(f"/customers/{old_id}", headers=headers)
    assert old_customer_check.json()["subscriber_number"] is None

    old_history = (await client.get(f"/customers/{old_id}/subscriber-history", headers=headers)).json()
    new_history = (await client.get(f"/customers/{new_id}/subscriber-history", headers=headers)).json()

    # Eski musterinin gecmisinde: assigned (ilk atama) + reassigned (elden cikti).
    assert [h["action"] for h in old_history] == ["assigned", "reassigned"]
    assert old_history[-1]["customer_id"] is None
    assert old_history[-1]["previous_customer_id"] == old_id

    # Yeni musterinin gecmisinde: reassigned (devraldi, previous_customer_id eski musteri).
    assert new_history[-1]["action"] == "reassigned"
    assert new_history[-1]["customer_id"] == new_id
    assert new_history[-1]["previous_customer_id"] == old_id
