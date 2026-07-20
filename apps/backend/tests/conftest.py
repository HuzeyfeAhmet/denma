"""Faz 8'den itibaren gercek PostgreSQL test veritabanina karsi calisan
entegrasyon testleri icin ortak yardimcilar.

Bu tur testler APP_ENV=test ortam degiskeni BASTAN itibaren set edilerek,
ayri bir pytest cagrisiyla calistirilmalidir (bkz. test_tenant_isolation.py'deki
gerekce: get_settings()/core.database.engine process basina cache'lenir):

    APP_ENV=test uv run pytest tests/test_xxx.py -v
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import httpx
import pytest

from src.core.config import get_settings

BACKEND_ROOT = Path(__file__).resolve().parent.parent


def require_test_database() -> None:
    """APP_ENV != 'test' ise veya migration basarisiz olursa modulu acikca
    skip eder. Her entegrasyon test dosyasinin kendi module-scoped autouse
    fixture'i icinde cagrilir."""
    settings = get_settings()
    if settings.app_env != "test":
        pytest.skip(
            "Bu test sadece APP_ENV=test ile calistirilmalidir, orn: "
            "'APP_ENV=test uv run pytest <dosya> -v'",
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


@pytest.fixture
async def client():
    from src.main import app

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


async def register_company(
    client: httpx.AsyncClient, *, company_name: str, admin_email: str, admin_password: str = "sifre1234"
) -> dict:
    response = await client.post(
        "/auth/register-company",
        json={
            "company_name": company_name,
            "admin_email": admin_email,
            "admin_password": admin_password,
            "admin_full_name": "Test Admin",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def create_super_admin_and_token(email_suffix: str) -> str:
    """Gercek DB'ye dogrudan bir super_admin User ekler (henuz bunun icin bir
    API akisi yok) ve gecerli bir access token uretir. Testlerde super_admin
    davranisini kanitlamak icin kullanilir."""
    from sqlalchemy import select

    from src.core.database import SessionLocal
    from src.core.roles import RoleName
    from src.core.security import create_access_token, hash_password
    from src.models.role import Role
    from src.models.user import User

    async with SessionLocal() as session:
        result = await session.execute(select(Role).where(Role.name == RoleName.SUPER_ADMIN))
        super_admin_role = result.scalar_one()

        user = User(
            company_id=None,
            email=f"super-{email_suffix}@example.com",
            hashed_password=hash_password("sifre1234"),
            full_name="Super Admin Test",
            role_id=super_admin_role.id,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        user_id = user.id

    return create_access_token(user_id=user_id, company_id=None, role=RoleName.SUPER_ADMIN)
