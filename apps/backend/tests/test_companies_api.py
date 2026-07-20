"""GET/PATCH /companies/me — gercek PostgreSQL test veritabanina karsi.

APP_ENV=test uv run pytest tests/test_companies_api.py -v
"""

import uuid

import pytest
from sqlalchemy import select

from tests.conftest import auth_headers, register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_get_my_company_returns_profile(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Test Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )

    response = await client.get("/companies/me", headers=auth_headers(tokens["access_token"]))

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == f"Test Firma {unique}"
    assert "slug" in body
    assert body["settings"] == {}


async def test_patch_my_company_updates_working_hours(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Test Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.patch(
        "/companies/me",
        headers=headers,
        json={
            "settings": {
                "working_hours": {"monday": {"open": "08:00", "close": "18:00", "is_closed": False}}
            }
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["settings"]["working_hours"]["monday"]["open"] == "08:00"


async def test_patch_my_company_cannot_change_slug(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Test Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    original = await client.get("/companies/me", headers=headers)
    original_slug = original.json()["slug"]

    # 'slug' CompanyUpdateRequest semasinda YOK; gonderilse bile pydantic
    # tarafindan yok sayilir (extra alan) — yapisal olarak degistirilemez.
    response = await client.patch(
        "/companies/me",
        headers=headers,
        json={"slug": "farkli-bir-slug", "name": "Guncellenmis Isim"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == original_slug
    assert body["name"] == "Guncellenmis Isim"


async def test_get_my_company_as_super_admin_returns_400(client):
    from src.core.database import SessionLocal
    from src.core.security import create_access_token, hash_password
    from src.models.role import Role
    from src.models.user import User

    unique = uuid.uuid4().hex[:8]

    async with SessionLocal() as session:
        result = await session.execute(select(Role).where(Role.name == "super_admin"))
        super_admin_role = result.scalar_one()

        super_admin_user = User(
            company_id=None,
            email=f"super-{unique}@example.com",
            hashed_password=hash_password("sifre1234"),
            full_name="Super Admin Test",
            role_id=super_admin_role.id,
        )
        session.add(super_admin_user)
        await session.commit()
        await session.refresh(super_admin_user)
        user_id = super_admin_user.id

    token = create_access_token(user_id=user_id, company_id=None, role="super_admin")

    response = await client.get("/companies/me", headers=auth_headers(token))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"
