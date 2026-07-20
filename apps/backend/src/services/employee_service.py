from __future__ import annotations

import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from src.core.roles import RoleName
from src.core.security import hash_password
from src.core.tenant import apply_tenant_scope
from src.models.role import Role
from src.models.user import User
from src.schemas.employee import EmployeeCreateRequest, EmployeeUpdateRequest

logger = structlog.get_logger(__name__)

# KRITIK GUVENLIK KISITI: bir firma_admini yeni calisan olustururken/rolunu
# degistirirken SADECE bu rollerden birini atayabilir. firma_admini veya
# super_admin rolunu KENDINE ya da baskasina ATAYAMAZ — bu, bir
# firma_admini'nin yetki yukseltmesini (privilege escalation) onler.
# super_admin bu kisita tabi degildir (bkz. _assert_role_assignable).
ASSIGNABLE_ROLES_BY_ADMIN = {RoleName.OPERATOR, RoleName.TESLIMATCI}

# Bir firma_admini (super_admin degil) baska bir firma_admini/super_admin
# kaydini DEGISTIREMEZ — admin'ler arasi ele gecirmeyi (lateral takeover)
# onler. Kendi kaydini duzenlemesi ayri kurallarla (is_active hairc) serbesttir.
PROTECTED_ROLES_FROM_PEER_ADMIN = {RoleName.FIRMA_ADMINI, RoleName.SUPER_ADMIN}


async def _get_role_by_name(db: AsyncSession, role_name: str) -> Role:
    # Roller sistem geneli sablonlardir (company_id IS NULL, bkz. Faz 6 seed data).
    result = await db.execute(select(Role).where(Role.name == role_name, Role.company_id.is_(None)))
    role = result.scalar_one_or_none()
    if role is None:
        raise ValidationError(f"Gecersiz rol: '{role_name}'")
    return role


def _assert_role_assignable(current_user: User, role_name: str) -> None:
    if current_user.role.name == RoleName.SUPER_ADMIN:
        return

    if role_name not in ASSIGNABLE_ROLES_BY_ADMIN:
        raise ForbiddenError(
            f"'{role_name}' rolunu atama yetkiniz yok. Atanabilir roller: "
            f"{sorted(ASSIGNABLE_ROLES_BY_ADMIN)}"
        )


def _assert_can_modify_peer(current_user: User, employee: User) -> None:
    """Bir firma_admini, kendisi disinda baska bir firma_admini/super_admin
    kaydini degistiremez (rol/aktiflik dahil) — admin'ler arasi ele gecirmeyi
    (lateral privilege takeover) onler. super_admin bu kisita tabi degildir."""
    if current_user.role.name == RoleName.SUPER_ADMIN:
        return
    if employee.id == current_user.id:
        return
    if employee.role.name in PROTECTED_ROLES_FROM_PEER_ADMIN:
        raise ForbiddenError("Baska bir firma_admini/super_admin hesabini degistiremezsiniz.")


async def create_employee(
    db: AsyncSession, current_user: User, payload: EmployeeCreateRequest
) -> User:
    if current_user.company_id is None:
        # Super admin herhangi bir firmaya bagli degildir (ADR-015); bu fonksiyon
        # "kendi firmama calisan ekle" islemidir ve firma baglami gerektirir.
        # Bu kontrol olmadan super_admin, company_id=NULL + operator/teslimatci
        # rollu "hayalet" kullanicilar yaratabilirdi (hicbir tenant'ta gorunmeyen,
        # bozuk kayitlar) — bkz. review bulgusu.
        raise BadRequestError(
            "Super admin bu islemi yapamaz; calisan eklemek bir firma baglami gerektirir."
        )

    _assert_role_assignable(current_user, payload.role_name)
    role = await _get_role_by_name(db, payload.role_name)

    # company_id HER ZAMAN current_user'dan alinir, request body'den ASLA
    # okunmaz — aksi halde bir firma_admini baska firmaya kullanici
    # ekleyebilirdi (bkz. docs/multi-tenant-architecture.md).
    employee = User(
        company_id=current_user.company_id,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        role_id=role.id,
    )
    db.add(employee)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        logger.warning("create_employee_duplicate_email", email=payload.email)
        raise ConflictError("Bu e-posta adresi zaten kayitli.") from exc

    return await get_employee(db, current_user, employee.id)


async def list_employees(db: AsyncSession, current_user: User) -> list[User]:
    stmt = apply_tenant_scope(select(User).options(selectinload(User.role)), User, current_user)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_employee(db: AsyncSession, current_user: User, employee_id: uuid.UUID) -> User:
    stmt = apply_tenant_scope(
        select(User).options(selectinload(User.role)).where(User.id == employee_id),
        User,
        current_user,
    )
    result = await db.execute(stmt)
    employee = result.scalar_one_or_none()
    if employee is None:
        raise NotFoundError("Calisan bulunamadi.")
    return employee


async def update_employee(
    db: AsyncSession, current_user: User, employee_id: uuid.UUID, payload: EmployeeUpdateRequest
) -> User:
    employee = await get_employee(db, current_user, employee_id)
    _assert_can_modify_peer(current_user, employee)

    if payload.is_active is not None:
        if employee_id == current_user.id and payload.is_active is False:
            # Kendi kendini pasiflestirme engeli (yanlislikla kendini
            # kilitlememesi icin, bkz. docs/company-management.md).
            raise BadRequestError("Kendi hesabinizi pasiflestiremezsiniz.")
        employee.is_active = payload.is_active

    if payload.role_name is not None:
        _assert_role_assignable(current_user, payload.role_name)
        role = await _get_role_by_name(db, payload.role_name)
        employee.role_id = role.id
        # `role` iliskisini de senkron guncelliyoruz: SessionLocal
        # expire_on_commit=False oldugu icin sadece role_id'yi degistirmek,
        # onceden (selectinload ile) yuklenmis olan `employee.role` nesnesini
        # oturum icinde bayat birakirdi (review sirasinda eklenen testle
        # yakalanan gercek bir bug).
        employee.role = role

    if payload.full_name is not None:
        employee.full_name = payload.full_name

    if payload.phone is not None:
        employee.phone = payload.phone

    await db.commit()

    # role iliskisini guncel haliyle (selectinload ile) tekrar yukle —
    # commit sonrasi senkron lazy-load MissingGreenlet hatasindan kacinmak icin.
    return await get_employee(db, current_user, employee_id)
