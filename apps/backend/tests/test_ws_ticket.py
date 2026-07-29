"""Faz 22: WebSocket ticket deseni — üretim, tek kullanımlık tüketim, süresi
dolmuş/geçersiz biletin reddi. Gerçek Redis'e karşı çalışır.

APP_ENV=test uv run pytest tests/test_ws_ticket.py -v
"""

import asyncio
import uuid

import pytest

from src.core.redis import get_redis_client
from src.core.ws_ticket import consume_ticket, issue_ticket
from tests._delivery_helpers import setup_company
from tests.conftest import require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_issue_then_consume_returns_identity():
    user_id = uuid.uuid4()
    company_id = uuid.uuid4()
    ticket = await issue_ticket(user_id, company_id, "firma_admini")

    identity = await consume_ticket(ticket)
    assert identity is not None
    assert identity["user_id"] == str(user_id)
    assert identity["company_id"] == str(company_id)
    assert identity["role"] == "firma_admini"


async def test_ticket_is_single_use():
    ticket = await issue_ticket(uuid.uuid4(), uuid.uuid4(), "operator")

    # İlk tüketim başarılı; ikinci tüketim None (bilet silindi — GETDEL).
    assert await consume_ticket(ticket) is not None
    assert await consume_ticket(ticket) is None


async def test_invalid_ticket_rejected():
    assert await consume_ticket("kesinlikle-var-olmayan-bilet") is None
    assert await consume_ticket("") is None


async def test_expired_ticket_rejected():
    ticket = await issue_ticket(uuid.uuid4(), uuid.uuid4(), "operator")

    # TTL'i çok kısaltıp süresinin dolmasını bekle → consume None döner.
    client = get_redis_client()
    try:
        await client.pexpire(f"ws_ticket:{ticket}", 30)
    finally:
        await client.aclose()
    await asyncio.sleep(0.1)

    assert await consume_ticket(ticket) is None


async def test_ws_ticket_endpoint_requires_auth_and_returns_ticket(client):
    # Kimliksiz istek reddedilir.
    unauth = await client.post("/ws-ticket")
    assert unauth.status_code == 401

    # Kimlikli istek bilet döner.
    admin, _slug, _unique = await setup_company(client)
    r = await client.post("/ws-ticket", headers=admin)
    assert r.status_code == 200
    body = r.json()
    assert body["expires_in"] == 60
    assert isinstance(body["ticket"], str) and len(body["ticket"]) > 20

    # Dönen bilet gerçekten tüketilebilir (uçtan uca).
    identity = await consume_ticket(body["ticket"])
    assert identity is not None
    assert identity["role"] == "firma_admini"
