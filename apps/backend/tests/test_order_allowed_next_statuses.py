"""OrderResponse.allowed_next_statuses hesaplanan alani — durum makinesinden
turetilir, frontend'in dinamik durum butonlari icin kullanilir (Faz 15,
Bolum 8.1). DRY: mantik core/order_state_machine.py'de tek yerde.

APP_ENV=test uv run pytest tests/test_order_allowed_next_statuses.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _create_order(client, headers, unique):
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "Musteri", "phone": "5321234567", "address": "Adres"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 50}
    )
    return (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
        )
    ).json()


async def test_allowed_next_statuses_reflects_state_machine(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    order_id = order["id"]

    # ADR-042 esnek akis: NEW -> preparing | out_for_delivery | cancelled
    # (deterministik sira: ileri once, iptal sonda). "confirmed" kaldirildi;
    # yeni siparis dogrudan "yolda"ya gecebilir, "hazirlanacak" opsiyoneldir.
    assert order["allowed_next_statuses"] == ["preparing", "out_for_delivery", "cancelled"]

    # Listede de mevcut olmali
    listed = (await client.get("/orders", headers=headers)).json()
    assert listed[0]["allowed_next_statuses"] == ["preparing", "out_for_delivery", "cancelled"]

    # PREPARING (hazirlanacak) sonrasi
    preparing = (
        await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": "preparing"})
    ).json()
    assert preparing["allowed_next_statuses"] == ["out_for_delivery", "cancelled"]


async def test_terminal_status_has_no_next_statuses(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    order = await _create_order(client, headers, unique)
    order_id = order["id"]

    cancelled = (
        await client.patch(f"/orders/{order_id}/status", headers=headers, json={"status": "cancelled"})
    ).json()
    # CANCELLED terminaldir — hicbir sonraki duruma gecilemez.
    assert cancelled["allowed_next_statuses"] == []
