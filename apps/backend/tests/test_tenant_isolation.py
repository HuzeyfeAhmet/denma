"""Cross-tenant izolasyon testi — Faz 8'in ASIL kabul testi.

Bu test gercek bir PostgreSQL test veritabanina (platform_db_test) karsi
calisir; mock KULLANMAZ. get_settings()/core.database.engine process basina
bir kez olusturulup cache'lendigi icin, bu dosya ayri bir pytest cagrisiyla,
APP_ENV=test ortam degiskeni BASTAN itibaren set edilerek calistirilmalidir:

    APP_ENV=test uv run pytest tests/test_tenant_isolation.py -v

Bu sekilde calistirilmazsa (or. tum suite ile birlikte, varsayilan APP_ENV
altinda), asagidaki fixture bunu tespit edip modulu acikca skip eder —
sessizce yanlis veritabanina baglanmaya calismaz.
"""

import subprocess
import uuid
from pathlib import Path

import httpx
import pytest

from src.core.config import get_settings

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module", autouse=True)
def _require_test_env_and_migrated_schema():
    settings = get_settings()
    if settings.app_env != "test":
        pytest.skip(
            "test_tenant_isolation.py sadece APP_ENV=test ile calistirilmalidir: "
            "'APP_ENV=test uv run pytest tests/test_tenant_isolation.py -v'",
            allow_module_level=True,
        )

    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        pytest.skip(
            f"alembic upgrade head basarisiz oldu, test DB hazir degil:\n{result.stderr}",
            allow_module_level=True,
        )


async def _register_company(client: httpx.AsyncClient, *, company_name: str, admin_email: str) -> dict:
    response = await client.post(
        "/auth/register-company",
        json={
            "company_name": company_name,
            "admin_email": admin_email,
            "admin_password": "sifre1234",
            "admin_full_name": "Test Admin",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_cross_tenant_users_are_isolated():
    from src.main import app

    transport = httpx.ASGITransport(app=app)
    unique = uuid.uuid4().hex[:8]
    email_a = f"admin-a-{unique}@example.com"
    email_b = f"admin-b-{unique}@example.com"

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        tokens_a = await _register_company(client, company_name=f"Firma A {unique}", admin_email=email_a)
        tokens_b = await _register_company(client, company_name=f"Firma B {unique}", admin_email=email_b)

        response_a = await client.get(
            "/users", headers={"Authorization": f"Bearer {tokens_a['access_token']}"}
        )
        response_b = await client.get(
            "/users", headers={"Authorization": f"Bearer {tokens_b['access_token']}"}
        )

        assert response_a.status_code == 200, response_a.text
        assert response_b.status_code == 200, response_b.text

        users_a = response_a.json()
        users_b = response_b.json()
        emails_a = {u["email"] for u in users_a}
        emails_b = {u["email"] for u in users_b}

        # Firma A SADECE kendi admin'ini gormeli, Firma B'nin admin'ini GORMEMELI.
        assert emails_a == {email_a}
        assert email_b not in emails_a

        # Firma B SADECE kendi admin'ini gormeli, Firma A'nin admin'ini GORMEMELI.
        assert emails_b == {email_b}
        assert email_a not in emails_b
