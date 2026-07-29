"""Faz 19 teslimat testleri için ortak yardımcılar (dosyalar arası paylaşılır)."""

from __future__ import annotations

import random
import uuid

from tests.conftest import auth_headers, register_company


def _unique_phone() -> str:
    # Gecerli TR cep formati: "5" + 9 rakam. Her cagride benzersiz — ayni firmada
    # (company_id, phone) unique kisitina takilmamak icin.
    return "5" + f"{random.randint(0, 999_999_999):09d}"


async def setup_company(client):
    """Yeni firma + admin döner: (admin_headers, slug, unique)."""
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]
    return admin_headers, slug, unique


async def create_teslimatci(client, admin_headers, slug, unique, suffix=""):
    """Bir teslimatci çalışan oluşturur ve giriş yapar. (deliverer_id, headers) döner."""
    email = f"teslimatci-{suffix}-{unique}@example.com"
    create = await client.post(
        "/employees",
        headers=admin_headers,
        json={"email": email, "password": "sifre1234", "full_name": "Teslimatci", "role_name": "teslimatci"},
    )
    assert create.status_code == 201, create.text
    deliverer_id = create.json()["id"]
    login = await client.post(
        "/auth/login", json={"company_slug": slug, "email": email, "password": "sifre1234"}
    )
    return deliverer_id, auth_headers(login.json()["access_token"])


async def create_operator(client, admin_headers, slug, unique):
    email = f"operator-{unique}@example.com"
    create = await client.post(
        "/employees",
        headers=admin_headers,
        json={"email": email, "password": "sifre1234", "full_name": "Operator", "role_name": "operator"},
    )
    assert create.status_code == 201, create.text
    login = await client.post(
        "/auth/login", json={"company_slug": slug, "email": email, "password": "sifre1234"}
    )
    return auth_headers(login.json()["access_token"])


async def create_order_ready(client, admin_headers, unique, quantity=1, priority="normal"):
    """Ürün+stok+müşteri+sipariş oluşturur, NEW durumunda order döner.
    `priority` ("normal"/"urgent") sipariş oluşturulurken geçilir (Faz 22)."""
    customer = (
        await client.post(
            "/customers", headers=admin_headers, json={"full_name": "M", "phone": _unique_phone(), "address": "A"}
        )
    ).json()
    product = (
        await client.post(
            "/products", headers=admin_headers, json={"name": f"Urun {unique}-{uuid.uuid4().hex[:4]}", "sales_price": "45.50"}
        )
    ).json()
    await client.post(
        f"/products/{product['id']}/stock-movements",
        headers=admin_headers,
        json={"movement_type": "in", "quantity": 100},
    )
    order = (
        await client.post(
            "/orders",
            headers=admin_headers,
            json={
                "customer_id": customer["id"],
                "items": [{"product_id": product["id"], "quantity": quantity}],
                "priority": priority,
            },
        )
    ).json()
    return order


async def advance(client, admin_headers, order_id, *statuses):
    for s in statuses:
        r = await client.patch(f"/orders/{order_id}/status", headers=admin_headers, json={"status": s})
        assert r.status_code == 200, r.text
