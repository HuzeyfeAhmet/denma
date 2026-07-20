from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.exceptions import BadRequestError, ForbiddenError, NotFoundError, ValidationError
from src.core.security import hash_password
from src.core.tenant import apply_tenant_scope
from src.models.role import Role
from src.models.user import User
from src.schemas.employee import EmployeeCreateRequest, EmployeeUpdateRequest

# KRITIK GUVENLIK KISITI: bir firma_admini yeni calisan olustururken/rolunu
# degistirirken SADECE bu rollerden birini atayabilir. firma_admini veya
# super_admin rolunu KENDINE ya da baskasina ATAYAMAZ — bu, bir
# firma_admini'nin yetki yukseltmesini (privilege escalation) onler.
# super_admin bu kisita tabi degildir (bkz. _assert_role_assignable).
ASSIGNABLE_ROLES_BY_ADMIN = {"operator", "teslimatci"}


async def _get_role_by_name(db: AsyncSession, role_name: str) -> Role:
    # Roller sistem geneli sablonlardir (company_id IS NULL, bkz. Faz 6 seed data).
    result = await db.execute(select(Role).where(Role.name == role_name, Role.company_id.is_(None)))
    role = result.scalar_one_or_none()
    if role is None:
        raise ValidationError(f"Gecersiz rol: '{role_name}'")
    return role


def _assert_role_assignable(current_user: User, role_name: str) -> None:
    if current_user.role.name == "super_admin":
        return

    if role_name not in ASSIGNABLE_ROLES_BY_ADMIN:
        raise ForbiddenError(
            f"'{role_name}' rolunu atama yetkiniz yok. Atanabilir roller: "
            f"{sorted(ASSIGNABLE_ROLES_BY_ADMIN)}"
        )


async def create_employee(
    db: AsyncSession, current_user: User, payload: EmployeeCreateRequest
) -> User:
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
    await db.commit()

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

    if payload.full_name is not None:
        employee.full_name = payload.full_name

    if payload.phone is not None:
        employee.phone = payload.phone

    await db.commit()

    # role iliskisini guncel haliyle (selectinload ile) tekrar yukle —
    # commit sonrasi senkron lazy-load MissingGreenlet hatasindan kacinmak icin.
    return await get_employee(db, current_user, employee_id)
