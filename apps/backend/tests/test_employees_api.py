"""POST/GET /employees — gercek PostgreSQL test veritabanina karsi.

APP_ENV=test uv run pytest tests/test_employees_api.py -v
"""

import uuid

import pytest

from tests.conftest import (
    auth_headers,
    create_super_admin_and_token,
    register_company,
    require_test_database,
)


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def test_create_employee_company_id_comes_from_current_user(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    company_response = await client.get("/companies/me", headers=headers)
    company_id = company_response.json()["id"]

    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"operator-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator Test",
            "phone": None,
            "role_name": "operator",
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == f"operator-{unique}@example.com"
    assert body["role_name"] == "operator"
    # EmployeeCreateRequest'te company_id alani YOK; yine de dogru firmaya
    # atandi cunku her zaman current_user'dan alinir.
    assert body["company_id"] == company_id


async def test_create_employee_cannot_assign_firma_admini_role(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"wannabe-admin-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Wannabe Admin",
            "role_name": "firma_admini",
        },
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


async def test_create_employee_cannot_assign_super_admin_role(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"wannabe-super-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Wannabe Super",
            "role_name": "super_admin",
        },
    )

    assert response.status_code == 403


async def test_list_employees_includes_admin_and_created_employee(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"teslimatci-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Teslimatci Test",
            "role_name": "teslimatci",
        },
    )

    response = await client.get("/employees", headers=headers)

    assert response.status_code == 200
    emails = {u["email"] for u in response.json()}
    assert f"admin-{unique}@example.com" in emails
    assert f"teslimatci-{unique}@example.com" in emails


async def test_operator_without_employee_manage_permission_is_forbidden(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    admin_headers = auth_headers(tokens["access_token"])

    slug = (await client.get("/companies/me", headers=admin_headers)).json()["slug"]

    create_response = await client.post(
        "/employees",
        headers=admin_headers,
        json={
            "email": f"operator2-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Operator 2",
            "role_name": "operator",
        },
    )
    employee_id = create_response.json()["id"]

    login_response = await client.post(
        "/auth/login",
        json={
            "company_slug": slug,
            "email": f"operator2-{unique}@example.com",
            "password": "sifre1234",
        },
    )
    operator_headers = auth_headers(login_response.json()["access_token"])

    # Operator rolunun 'employee.manage' izni yok (Faz 6 seed data) — kendi
    # kaydini bile bu endpoint'ten goremez.
    response = await client.get(f"/employees/{employee_id}", headers=operator_headers)

    assert response.status_code == 403


async def test_super_admin_cannot_create_employee_without_company_context(client):
    unique = uuid.uuid4().hex[:8]
    token = await create_super_admin_and_token(unique)
    headers = auth_headers(token)

    # Review bulgusu: super_admin'in company_id'si NULL'dur; bu endpoint
    # "kendi firmama calisan ekle" islemidir ve firma baglami gerektirir.
    # Bu kontrol olmadan company_id=NULL + operator/teslimatci rollu
    # "hayalet" bir kullanici yaratilirdi.
    response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"ghost-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Ghost Employee",
            "role_name": "operator",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


async def test_create_employee_duplicate_email_returns_409(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    duplicate_email = f"tekrar-{unique}@example.com"

    payload = {
        "email": duplicate_email,
        "password": "sifre1234",
        "full_name": "Ilk Kayit",
        "role_name": "operator",
    }
    first_response = await client.post("/employees", headers=headers, json=payload)
    assert first_response.status_code == 201, first_response.text

    second_response = await client.post(
        "/employees",
        headers=headers,
        json={**payload, "full_name": "Tekrar Kayit"},
    )

    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "CONFLICT"


async def test_patch_employee_role_change_allowed_between_non_admin_roles(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"degisecek-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Degisecek Calisan",
            "role_name": "operator",
        },
    )
    employee_id = create_response.json()["id"]

    response = await client.patch(
        f"/employees/{employee_id}",
        headers=headers,
        json={"role_name": "teslimatci"},
    )

    assert response.status_code == 200
    assert response.json()["role_name"] == "teslimatci"


async def test_patch_employee_role_change_blocks_escalation_to_firma_admini(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])

    create_response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"yukselecek-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Yukselecek Calisan",
            "role_name": "operator",
        },
    )
    employee_id = create_response.json()["id"]

    # PATCH ile mevcut bir calisanin rolunu firma_admini'ye yukseltmek de
    # POST ile ayni sekilde ASSIGNABLE_ROLES_BY_ADMIN kisitina tabi olmali.
    response = await client.patch(
        f"/employees/{employee_id}",
        headers=headers,
        json={"role_name": "firma_admini"},
    )

    assert response.status_code == 403


async def test_firma_admini_cannot_modify_another_firma_admini(client):
    unique = uuid.uuid4().hex[:8]
    tokens = await register_company(
        client, company_name=f"Firma {unique}", admin_email=f"admin-{unique}@example.com"
    )
    headers = auth_headers(tokens["access_token"])
    slug = (await client.get("/companies/me", headers=headers)).json()["slug"]

    # Ikinci bir firma_admini olustur (super_admin token'i ile atlanmasi
    # gereken yolu simule etmek yerine, dogrudan super_admin'in
    # yetkilendirilebilecegi tek yol; burada ikinci admin'i normal akisla
    # degil, once operator olarak ekleyip DB'de rolunu firma_admini'ye
    # cevirerek kuruyoruz cunku ASSIGNABLE_ROLES_BY_ADMIN zaten API'den
    # firma_admini atanmasini engelliyor).
    from sqlalchemy import select

    from src.core.database import SessionLocal
    from src.core.roles import RoleName
    from src.models.role import Role
    from src.models.user import User

    create_response = await client.post(
        "/employees",
        headers=headers,
        json={
            "email": f"ikinci-admin-{unique}@example.com",
            "password": "sifre1234",
            "full_name": "Ikinci Admin",
            "role_name": "operator",
        },
    )
    second_admin_id = uuid.UUID(create_response.json()["id"])

    async with SessionLocal() as session:
        role_result = await session.execute(
            select(Role).where(Role.name == RoleName.FIRMA_ADMINI, Role.company_id.is_(None))
        )
        firma_admini_role = role_result.scalar_one()
        user_result = await session.execute(select(User).where(User.id == second_admin_id))
        second_admin = user_result.scalar_one()
        second_admin.role_id = firma_admini_role.id
        await session.commit()

    login_response = await client.post(
        "/auth/login",
        json={
            "company_slug": slug,
            "email": f"ikinci-admin-{unique}@example.com",
            "password": "sifre1234",
        },
    )
    second_admin_headers = auth_headers(login_response.json()["access_token"])

    # Ikinci firma_admini, ILK firma_admini'nin (kurucu admin) kaydini
    # degistirmeye calisiyor — bu, admin'ler arasi ele gecirmeyi (lateral
    # takeover) onlemek icin engellenmelidir.
    founding_admin_id = (await client.get("/users/me", headers=headers)).json()["id"]

    response = await client.patch(
        f"/employees/{founding_admin_id}",
        headers=second_admin_headers,
        json={"role_name": "operator"},
    )

    assert response.status_code == 403
