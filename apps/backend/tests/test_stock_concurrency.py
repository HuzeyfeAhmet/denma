"""KRITIK — bu fazin gercek kabul testi. `record_stock_movement()`'in
`SELECT ... FOR UPDATE` satir kilidi kullandigini kanitlar: stock_quantity=1
iken iki es zamanli cikis istegi ayni anda tetiklenir. Kilit gercekten
calisiyorsa sadece biri basarili olur, digeri 409 alir, stock_quantity ASLA
negatif olmaz. Kilit olmasaydi (naif "oku-degistir-yaz" mantigi), iki istek de
ayni stock_quantity=1'i okuyup dusurebilir, sonuc -1 gibi tutarsiz bir deger
olurdu.

APP_ENV=test uv run pytest tests/test_stock_concurrency.py -v
"""

import asyncio
import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_two_concurrent_out_movements_only_one_succeeds(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Es Zamanlilik Testi {unique}", "sales_price": "10.00"}
    )
    product_id = product_response.json()["id"]

    # Stok tam olarak 1 adet — iki istek de bu TEK adedi almaya calisacak.
    await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 1}
    )

    async def attempt_out():
        return await client.post(
            f"/products/{product_id}/stock-movements",
            headers=headers,
            json={"movement_type": "out", "quantity": 1},
        )

    results = await asyncio.gather(attempt_out(), attempt_out())
    status_codes = sorted(r.status_code for r in results)

    # Tam olarak biri basarili (201), digeri yetersiz stok (409) olmali.
    assert status_codes == [201, 409], f"Beklenmeyen durum kodlari: {status_codes}"

    # KRITIK: stock_quantity ASLA negatif olmamali, tam olarak 0 kalmali.
    product_get = await client.get(f"/products/{product_id}", headers=headers)
    final_quantity = product_get.json()["stock_quantity"]
    assert final_quantity == 0, f"stock_quantity tutarsiz: {final_quantity} (negatif/hatali olabilirdi)"

    # Sadece BIR basarili "out" hareketi kaydedilmis olmali (ilk "in" ile birlikte 2 kayit).
    history = await client.get(f"/products/{product_id}/stock-movements", headers=headers)
    movements = history.json()
    assert len(movements) == 2
    out_movements = [m for m in movements if m["movement_type"] == "out"]
    assert len(out_movements) == 1
    assert out_movements[0]["previous_quantity"] == 1
    assert out_movements[0]["new_quantity"] == 0


async def test_many_concurrent_out_movements_never_go_negative(client):
    """Daha agresif bir varyant: stok=5 iken 10 es zamanli 1'er adetlik cikis
    denemesi — tam olarak 5'i basarili olmali, 5'i 409 almali, stok asla
    negatife dusmemeli."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    product_response = await client.post(
        "/products", headers=headers, json={"name": f"Yogun Es Zamanlilik {unique}", "sales_price": "10.00"}
    )
    product_id = product_response.json()["id"]

    await client.post(
        f"/products/{product_id}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 5}
    )

    async def attempt_out():
        return await client.post(
            f"/products/{product_id}/stock-movements",
            headers=headers,
            json={"movement_type": "out", "quantity": 1},
        )

    results = await asyncio.gather(*[attempt_out() for _ in range(10)])
    success_count = sum(1 for r in results if r.status_code == 201)
    conflict_count = sum(1 for r in results if r.status_code == 409)

    assert success_count == 5
    assert conflict_count == 5

    product_get = await client.get(f"/products/{product_id}", headers=headers)
    assert product_get.json()["stock_quantity"] == 0
