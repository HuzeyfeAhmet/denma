"""KRİTİK: aynı sipariş için gelir kaydı iki kez oluşamaz — (company_id,
reference_type, reference_id) kısmi unique index'i (ADR-034) çalışır.

Durum makinesi zaten DELIVERED'ı terminal yaptığı için normal akışta çifte
kayıt zaten olamaz; bu test, katmanlı savunma olarak eklenen veritabanı
index'inin de gerçekten çalıştığını doğrudan kanıtlar.

APP_ENV=test uv run pytest tests/test_finance_no_double_entry.py -v
"""

import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from src.core.database import SessionLocal
from src.models.finance_entry import FinanceEntry
from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_duplicate_order_revenue_entry_rejected(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    customer = (
        await client.post(
            "/customers", headers=headers, json={"full_name": "M", "phone": "5321234567", "address": "A"}
        )
    ).json()
    product = (
        await client.post("/products", headers=headers, json={"name": f"Urun {unique}", "sales_price": "10.00"})
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements", headers=headers, json={"movement_type": "in", "quantity": 10}
    )
    order = (
        await client.post(
            "/orders",
            headers=headers,
            json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]},
        )
    ).json()
    for s in ["confirmed", "preparing", "out_for_delivery", "delivered"]:
        await client.patch(f"/orders/{order['id']}/status", headers=headers, json={"status": s})

    # Otomatik olusan gelir kaydinin referans/firma/kullanici bilgilerini al.
    entries = (await client.get("/finance/entries", headers=headers)).json()
    auto = next(e for e in entries if e["category"] == "order_revenue")

    # AYNI referansla ikinci bir kayit eklemeye calis -> unique index reddetmeli.
    async with SessionLocal() as db:
        duplicate = FinanceEntry(
            company_id=uuid.UUID(auto["company_id"]),
            entry_type="income",
            category="order_revenue",
            amount=Decimal("10.00"),
            entry_date=date.today(),
            reference_type="order",
            reference_id=uuid.UUID(auto["reference_id"]),
            created_by_user_id=uuid.UUID(auto["created_by_user_id"]),
        )
        db.add(duplicate)
        with pytest.raises(IntegrityError):
            await db.commit()


async def test_manual_entries_without_reference_are_not_blocked(client):
    """reference_type IS NULL olan manuel kayitlar kismi index'e TABI DEGILDIR —
    ayni kategoriden istenildigi kadar manuel kayit girilebilir."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    for _ in range(3):
        r = await client.post(
            "/finance/entries",
            headers=headers,
            json={"entry_type": "expense", "category": "fuel", "amount": "100.00"},
        )
        assert r.status_code == 201
    entries = (await client.get("/finance/entries", headers=headers)).json()
    assert len([e for e in entries if e["category"] == "fuel"]) == 3
