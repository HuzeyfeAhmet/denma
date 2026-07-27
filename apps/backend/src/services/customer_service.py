from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError, ValidationError
from src.core.phone_utils import normalize_phone_number
from src.core.tenant import apply_tenant_scope
from src.models.customer import Customer
from src.models.order import Order
from src.models.order_item import OrderItem
from src.models.product import Product
from src.models.subscriber_history import SubscriberAction, SubscriberNumberHistory
from src.models.user import User
from src.schemas.customer import (
    CustomerCreateRequest,
    CustomerSummaryResponse,
    CustomerUpdateRequest,
)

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


async def get_customer_summary(
    db: AsyncSession, current_user: User, customer_id: uuid.UUID
) -> CustomerSummaryResponse:
    """Musterinin turetilmis ozeti — SORGU ZAMANINDA hesaplanir (denormalize
    DEGIL, ADR-023 karariyla tutarli): toplam siparis sayisi, son siparis
    tarihi, favori urun (en cok adet sipariş edilen). Faz 10'da 'Faz 14+'ta
    eklenecek' diye birakilan AÇIK KARAR bu fazda kapatildi."""
    await get_customer(db, current_user, customer_id)  # tenant-scoped varlik kontrolu (404)

    totals = (
        await db.execute(
            apply_tenant_scope(
                select(func.count(Order.id), func.max(Order.created_at)).where(
                    Order.customer_id == customer_id
                ),
                Order,
                current_user,
            )
        )
    ).one()
    total_order_count, last_order_date = totals

    # Favori urun: musterinin tum kalemlerinde en cok adet sipariş edilen urun.
    fav = (
        await db.execute(
            apply_tenant_scope(
                select(OrderItem.product_id, func.sum(OrderItem.quantity).label("total_qty"))
                .join(Order, OrderItem.order_id == Order.id)
                .where(Order.customer_id == customer_id)
                .group_by(OrderItem.product_id)
                .order_by(func.sum(OrderItem.quantity).desc())
                .limit(1),
                OrderItem,
                current_user,
            )
        )
    ).first()

    favorite_product_name: str | None = None
    if fav is not None:
        product = (
            await db.execute(
                apply_tenant_scope(
                    select(Product).where(Product.id == fav[0]), Product, current_user
                )
            )
        ).scalar_one_or_none()
        favorite_product_name = product.name if product else None

    return CustomerSummaryResponse(
        customer_id=customer_id,
        total_order_count=total_order_count,
        last_order_date=last_order_date,
        favorite_product_name=favorite_product_name,
    )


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


async def search_customer_by_subscriber_number(
    db: AsyncSession, current_user: User, raw_subscriber_number: str
) -> Customer:
    """AI'in ileride (Faz 26-27) ASK_SUBSCRIBER_NUMBER -> LOOKUP_CUSTOMER
    adimlarinin dayanacagi arama (bkz. docs/subscriber-system.md)."""
    value = raw_subscriber_number.strip()
    if not value:
        raise ValidationError("Abone numarasi bos olamaz.")
    stmt = apply_tenant_scope(
        select(Customer).where(Customer.subscriber_number == value), Customer, current_user
    )
    result = await db.execute(stmt)
    customer = result.scalar_one_or_none()
    if customer is None:
        raise NotFoundError("Musteri bulunamadi.")
    return customer


def _history_entry(
    *,
    current_user: User,
    subscriber_number: str,
    action: SubscriberAction,
    customer_id: uuid.UUID | None,
    previous_customer_id: uuid.UUID | None,
    note: str | None = None,
) -> SubscriberNumberHistory:
    return SubscriberNumberHistory(
        company_id=current_user.company_id,
        subscriber_number=subscriber_number,
        action=action,
        customer_id=customer_id,
        previous_customer_id=previous_customer_id,
        changed_by_user_id=current_user.id,
        note=note,
    )


async def set_subscriber_number(
    db: AsyncSession,
    current_user: User,
    customer_id: uuid.UUID,
    *,
    subscriber_number: str | None,
    force_reassign: bool = False,
) -> Customer:
    """Abone numarasi atama/devretme/kaldirma.

    NOT: `async with db.begin():` KULLANILMAZ — bu fonksiyona gelindiginde
    session zaten (require_permission -> get_current_user'in calistirdigi
    sorgu yuzunden) bir "autobegin" transaction'a sahiptir; `db.begin()` bu
    durumda "A transaction is already begun on this Session" hatasi verir.
    Bunun yerine (diger servislerdeki create_employee/create_customer ile
    ayni desen) yazma islemleri yapilir ve TEK bir `db.commit()` ile kapatilir.

    Devretme tenant-scoped'tur: hem hedef musteri hem numaranin mevcut sahibi
    apply_tenant_scope ile current_user.company_id'ye ait olmak zorundadir —
    aksi halde bir firma baska bir firmanin musterisinden numara "calabilirdi"
    (bkz. docs/subscriber-system.md, tests/test_subscriber_isolation.py).
    """
    stmt = apply_tenant_scope(
        select(Customer).where(Customer.id == customer_id), Customer, current_user
    )
    customer = (await db.execute(stmt)).scalar_one_or_none()
    if customer is None:
        raise NotFoundError("Musteri bulunamadi.")

    if subscriber_number is None:
        # Kaldirma: mevcut numara varsa dusurulur, yoksa no-op.
        if customer.subscriber_number is not None:
            removed_number = customer.subscriber_number
            customer.subscriber_number = None
            db.add(
                _history_entry(
                    current_user=current_user,
                    subscriber_number=removed_number,
                    action=SubscriberAction.REMOVED,
                    customer_id=None,
                    previous_customer_id=customer.id,
                )
            )
            await db.commit()
            await db.refresh(customer)
        return customer

    value = subscriber_number.strip()
    if not value:
        raise ValidationError("Abone numarasi bos olamaz.")

    if customer.subscriber_number == value:
        return customer  # no-op, ayni numara zaten atanmis

    holder_stmt = apply_tenant_scope(
        select(Customer).where(Customer.subscriber_number == value, Customer.id != customer.id),
        Customer,
        current_user,
    )
    holder = (await db.execute(holder_stmt)).scalar_one_or_none()

    if holder is not None:
        if not force_reassign:
            raise ConflictError(
                f"Bu abone numarasi zaten '{holder.full_name}' adli musteriye "
                "atanmis; devretmek icin force_reassign=true gonderin."
            )
        # Devir: once eski sahipten dusurulur ve FLUSH edilir — ayni flush
        # icinde iki UPDATE'in sirasi garantili degildir, unique constraint
        # gecici olarak ihlal edilebilirdi.
        holder.subscriber_number = None
        await db.flush()
        # Iki ayri kayit: biri eski musterinin gecmisinde "elden cikti",
        # digeri yeni musterinin gecmisinde "devraldi" olarak gorunur.
        db.add(
            _history_entry(
                current_user=current_user,
                subscriber_number=value,
                action=SubscriberAction.REASSIGNED,
                customer_id=None,
                previous_customer_id=holder.id,
            )
        )
        db.add(
            _history_entry(
                current_user=current_user,
                subscriber_number=value,
                action=SubscriberAction.REASSIGNED,
                customer_id=customer.id,
                previous_customer_id=holder.id,
            )
        )
    else:
        db.add(
            _history_entry(
                current_user=current_user,
                subscriber_number=value,
                action=SubscriberAction.ASSIGNED,
                customer_id=customer.id,
                previous_customer_id=None,
            )
        )

    # Musterinin onceden FARKLI bir numarasi varsa, o numaranin birakildigi
    # da ayrica kayda gecer.
    if customer.subscriber_number is not None:
        db.add(
            _history_entry(
                current_user=current_user,
                subscriber_number=customer.subscriber_number,
                action=SubscriberAction.REMOVED,
                customer_id=None,
                previous_customer_id=customer.id,
            )
        )

    customer.subscriber_number = value

    try:
        await db.commit()
    except IntegrityError as exc:
        # Es zamanli iki istegin ayni numarayi almasi gibi yarim durumlar.
        await db.rollback()
        raise ConflictError("Bu abone numarasi zaten baska bir musteriye atanmis.") from exc

    await db.refresh(customer)
    return customer


async def list_subscriber_history(
    db: AsyncSession, current_user: User, customer_id: uuid.UUID
) -> list[SubscriberNumberHistory]:
    """Musterinin hem 'sahip oldugu donemler' (customer_id) hem 'ondan alinan'
    (customer_id IS NULL + previous_customer_id) kayitlarini kronolojik listeler.

    DIKKAT: sadece `previous_customer_id == customer_id` ile filtrelemek
    YANLIS olurdu — bir devirde (reassign) IKI kayit da ayni previous_customer_id
    degerini tasir (biri eski sahibin "elden cikardigi" kaydi, digeri yeni
    sahibin "devraldigi" kaydi). `customer_id IS NULL` sarti eklenerek, yeni
    sahibin kendi customer_id'siyle isaretlenmis kaydi bu filtreye YANLISLIKLA
    dahil olmaktan cikarilir (bkz. tests/test_subscriber_reassignment.py)."""
    await get_customer(db, current_user, customer_id)  # tenant-scoped varlik kontrolu (404)

    stmt = apply_tenant_scope(
        select(SubscriberNumberHistory).where(
            (SubscriberNumberHistory.customer_id == customer_id)
            | (
                SubscriberNumberHistory.customer_id.is_(None)
                & (SubscriberNumberHistory.previous_customer_id == customer_id)
            )
        ),
        SubscriberNumberHistory,
        current_user,
    ).order_by(SubscriberNumberHistory.created_at)
    result = await db.execute(stmt)
    return list(result.scalars().all())
