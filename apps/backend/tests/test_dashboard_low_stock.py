"""Dashboard düşük stok kartı — doğru listeler, 10 sınırı çalışır.

APP_ENV=test uv run pytest tests/test_dashboard_low_stock.py -v
"""

import uuid

import pytest

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _register(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    return auth_headers(tokens["access_token"]), unique


async def test_low_stock_products_listed(client):
    headers, unique = await _register(client)

    # min_stock_level=5, stok=0 -> dusuk stok.
    low = (
        await client.post(
            "/products",
            headers=headers,
            json={"name": f"Dusuk {unique}", "sales_price": "10.00", "min_stock_level": 5},
        )
    ).json()

    # Yeterli stoklu bir kontrol urunu: min_stock_level=0 -> 0<=0 True olur,
    # bu yuzden stok ekleyip esigin uzerine cikaralim.
    ok = (
        await client.post(
            "/products",
            headers=headers,
            json={"name": f"Yeterli {unique}", "sales_price": "10.00", "min_stock_level": 2},
        )
    ).json()
    await client.post(
        f"/products/{ok['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 10}
    )

    summary = (await client.get("/dashboard/summary", headers=headers)).json()
    ids = [p["id"] for p in summary["low_stock_products"]]
    assert low["id"] in ids
    assert ok["id"] not in ids

    entry = next(p for p in summary["low_stock_products"] if p["id"] == low["id"])
    assert entry["name"] == f"Dusuk {unique}"
    assert entry["stock_quantity"] == 0
    assert entry["min_stock_level"] == 5


async def test_low_stock_limited_to_10(client):
    headers, unique = await _register(client)

    # 12 dusuk stoklu urun olustur (hepsi stok=0, min_stock_level=1).
    for i in range(12):
        await client.post(
            "/products",
            headers=headers,
            json={"name": f"Urun {unique}-{i:02d}", "sales_price": "1.00", "min_stock_level": 1},
        )

    summary = (await client.get("/dashboard/summary", headers=headers)).json()
    assert len(summary["low_stock_products"]) == 10  # sinir
