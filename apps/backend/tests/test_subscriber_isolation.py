"""KRITIK: Firma A'nin musterisinin abone numarasi Firma B tarafindan
"calinamamali" — tenant izolasyonu (bkz. Faz 8, CLAUDE.md 4.6 kirmizi cizgi).

APP_ENV=test uv run pytest tests/test_subscriber_isolation.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_same_subscriber_number_string_is_independent_across_companies(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    customer_a_response = await client.post(
        "/customers", headers=headers_a, json={"full_name": "Firma A Musterisi", "phone": "5325551100"}
    )
    customer_a_id = customer_a_response.json()["id"]
    await client.patch(
        f"/customers/{customer_a_id}/subscriber-number",
        headers=headers_a,
        json={"subscriber_number": "AB-5001"},
    )

    customer_b_response = await client.post(
        "/customers", headers=headers_b, json={"full_name": "Firma B Musterisi", "phone": "5325552200"}
    )
    customer_b_id = customer_b_response.json()["id"]

    # Firma B, AYNI abone numarasi string'ini kendi musterisine force_reassign
    # ile atamaya calisiyor — (company_id, subscriber_number) kisiti firma
    # bazli oldugu icin bu bir "cakisma" DEGILDIR (tipki telefon numaralari
    # gibi, bkz. test_customers_isolation.py) ve basarili olmalidir.
    response = await client.patch(
        f"/customers/{customer_b_id}/subscriber-number",
        headers=headers_b,
        json={"subscriber_number": "AB-5001", "force_reassign": True},
    )
    assert response.status_code == 200, response.text

    # KRITIK: Firma A'nin musterisi bu islemden HIC ETKILENMEMIS olmali —
    # abone numarasi hala uzerinde, "calinmamis".
    customer_a_check = await client.get(f"/customers/{customer_a_id}", headers=headers_a)
    assert customer_a_check.json()["subscriber_number"] == "AB-5001"

    # Firma A'nin gecmisinde Firma B'nin islemiyle ilgili HICBIR kayit olmamali.
    history_a = (await client.get(f"/customers/{customer_a_id}/subscriber-history", headers=headers_a)).json()
    assert [h["action"] for h in history_a] == ["assigned"]


async def test_cannot_target_another_companys_customer_directly(client):
    unique = uuid.uuid4().hex[:8]
    tokens_a = await register_company(
        client, company_name=f"Firma A {unique}", admin_email=f"admin-a-{unique}@example.com"
    )
    tokens_b = await register_company(
        client, company_name=f"Firma B {unique}", admin_email=f"admin-b-{unique}@example.com"
    )
    headers_a = auth_headers(tokens_a["access_token"])
    headers_b = auth_headers(tokens_b["access_token"])

    customer_a_response = await client.post(
        "/customers", headers=headers_a, json={"full_name": "Firma A Musterisi", "phone": "5325553300"}
    )
    customer_a_id = customer_a_response.json()["id"]

    # Firma B, Firma A'nin musterisinin ID'sini bilse bile dogrudan hedefleyemez.
    response = await client.patch(
        f"/customers/{customer_a_id}/subscriber-number",
        headers=headers_b,
        json={"subscriber_number": "AB-5002"},
    )

    assert response.status_code == 404

    history_response = await client.get(f"/customers/{customer_a_id}/subscriber-history", headers=headers_b)
    assert history_response.status_code == 404
