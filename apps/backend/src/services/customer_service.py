from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError
from src.core.phone_utils import normalize_phone_number
from src.core.tenant import apply_tenant_scope
from src.models.customer import Customer
from src.models.user import User
from src.schemas.customer import CustomerCreateRequest, CustomerUpdateRequest

_DUPLICATE_PHONE_MESSAGE = "Bu telefon numarasi zaten kayitli."


async def create_customer(
    db: AsyncSession, current_user: User, payload: CustomerCreateRequest
) -> Customer:
    normalized_phone = normalize_phone_number(payload.phone)

    # company_id HER ZAMAN current_user'dan alinir, request body'de bu alan
    # hic yoktur (bkz. docs/multi-tenant-architecture.md).
    customer = Customer(
        company_id=current_user.company_id,
        full_name=payload.full_name,
        phone=normalized_phone,
        address=payload.address,
        neighborhood=payload.neighborhood,
        notes=payload.notes,
    )
    db.add(customer)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(_DUPLICATE_PHONE_MESSAGE) from exc

    await db.refresh(customer)
    return customer


async def list_customers(
    db: AsyncSession,
    current_user: User,
    *,
    name: str | None = None,
    phone: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Customer]:
    stmt = apply_tenant_scope(select(Customer), Customer, current_user)

    if name:
        stmt = stmt.where(Customer.full_name.ilike(f"%{name}%"))
    if phone:
        # Bu genel liste filtresidir — kismi/tamamlanmamis girdilere de izin
        # verir (kullanici yazarken arama), bu yuzden normalize_phone_number()
        # ile KATI dogrulama yapilmaz. Tam ve normalize edilmis eslesme icin
        # bkz. search_customer_by_phone (GET /customers/search).
        digits_only = "".join(ch for ch in phone if ch.isdigit())
        stmt = stmt.where(Customer.phone.ilike(f"%{digits_only}%"))

    stmt = stmt.order_by(Customer.full_name).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_customer(db: AsyncSession, current_user: User, customer_id: uuid.UUID) -> Customer:
    stmt = apply_tenant_scope(
        select(Customer).where(Customer.id == customer_id), Customer, current_user
    )
    result = await db.execute(stmt)
    customer = result.scalar_one_or_none()
    if customer is None:
        raise NotFoundError("Musteri bulunamadi.")
    return customer


async def update_customer(
    db: AsyncSession, current_user: User, customer_id: uuid.UUID, payload: CustomerUpdateRequest
) -> Customer:
    customer = await get_customer(db, current_user, customer_id)

    if payload.full_name is not None:
        customer.full_name = payload.full_name
    if payload.phone is not None:
        customer.phone = normalize_phone_number(payload.phone)
    if payload.address is not None:
        customer.address = payload.address
    if payload.neighborhood is not None:
        customer.neighborhood = payload.neighborhood
    if payload.notes is not None:
        customer.notes = payload.notes

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(_DUPLICATE_PHONE_MESSAGE) from exc

    await db.refresh(customer)
    return customer


async def deactivate_customer(db: AsyncSession, current_user: User, customer_id: uuid.UUID) -> Customer:
    # Hard delete yok (Faz 9 prensibi, bkz. docs/security-and-compliance.md) —
    # sadece is_active=False yapilir.
    customer = await get_customer(db, current_user, customer_id)
    customer.is_active = False
    await db.commit()
    await db.refresh(customer)
    return customer


async def search_customer_by_phone(db: AsyncSession, current_user: User, raw_phone: str) -> Customer:
    """AI'in ileride (Faz 23+) LOOKUP_CUSTOMER adiminin dayanacagi arama.
    Tam ve normalize edilmis eslesme yapar (bkz. docs/customer-management.md)."""
    normalized_phone = normalize_phone_number(raw_phone)
    stmt = apply_tenant_scope(
        select(Customer).where(Customer.phone == normalized_phone), Customer, current_user
    )
    result = await db.execute(stmt)
    customer = result.scalar_one_or_none()
    if customer is None:
        raise NotFoundError("Musteri bulunamadi.")
    return customer
