from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, case, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from src.core.order_state_machine import EDITABLE_STATUSES, is_transition_allowed
from src.core.roles import RoleName
from src.core.tenant import apply_tenant_scope
from src.models.customer import Customer
from src.models.order import Order, OrderPriority, OrderStatus
from src.models.order_item import OrderItem
from src.models.product import Product
from src.models.user import User
from src.schemas.order import (
    DeliveryItem,
    DeliveryOrderResponse,
    OrderItemInput,
    OrderUpdateRequest,
)
from src.services import finance_service, notification_service, stock_service

# Bu rollerin (Faz 8'den beri) order.manage izni "her seyi yapabilir"
# anlamina gelir; teslimatci ise DAR kapsamlidir (bkz.
# _authorize_status_change, docs/delivery-system.md).
_GENERAL_ORDER_MANAGERS = (RoleName.FIRMA_ADMINI, RoleName.OPERATOR, RoleName.SUPER_ADMIN)

# NOT: Bagimlilik TEK YONLU — order_service -> finance_service. finance_service
# ASLA order_service'i import etmez (dairesel import onlenir, Faz 17 Bolum 5).


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_today_bounds() -> tuple[datetime, datetime]:
    start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def _authorize_status_change(
    current_user: User, order: Order, current_status: OrderStatus, target_status: OrderStatus
) -> None:
    """ROL-KAPSAMLI DURUM GEÇİŞİ (Faz 19). require_permission()/require_any_
    permission() sadece "bu endpoint'e genel erişim var mı" sorusuna cevap
    verir; teslimatci için burada EK, satır-seviyesi bir sahiplik+durum kısıtı
    uygulanır (order.deliverer_id == current_user.id ve yalnız
    OUT_FOR_DELIVERY→DELIVERED). Bu ikinci katman her zaman servis fonksiyonunun
    içinde, dependency'nin dışında yaşar (Faz 9 ASSIGNABLE_ROLES_BY_ADMIN ile
    aynı felsefe — bkz. docs/multi-tenant-architecture.md "Rol-Kapsamlı Durum
    Geçişi", docs/delivery-system.md)."""
    role_name = current_user.role.name if current_user.role else None

    if role_name == RoleName.TESLIMATCI:
        if order.deliverer_id != current_user.id:
            raise ForbiddenError("Bu siparis size atanmamis.")
        if not (
            current_status == OrderStatus.OUT_FOR_DELIVERY
            and target_status == OrderStatus.DELIVERED
        ):
            raise ForbiddenError("Teslimatcilar sadece 'teslim edildi' islemini yapabilir.")
    elif role_name not in _GENERAL_ORDER_MANAGERS:
        raise ForbiddenError("Bu islem icin yetkiniz yok.")


async def _get_order_scoped(db: AsyncSession, current_user: User, order_id: uuid.UUID) -> Order:
    stmt = apply_tenant_scope(
        select(Order).where(Order.id == order_id).options(selectinload(Order.items)),
        Order,
        current_user,
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if order is None:
        raise NotFoundError("Siparis bulunamadi.")
    return order


# Faz 22: acil sipariş bildirimi iki role birden gider. `recipient_role` tek bir
# string olduğundan iki role tek kayıtla hedeflenemez — bilinçli olarak iki ayrı
# bildirim oluşturulur (bkz. notification_service, docs/notification-system.md).
_URGENT_ORDER_RECIPIENT_ROLES = (RoleName.FIRMA_ADMINI.value, RoleName.OPERATOR.value)


async def _notify_urgent_order(db: AsyncSession, order: Order) -> None:
    """Bir sipariş acil hale geldiğinde (oluşturma veya NORMAL→URGENT geçişi)
    firma_admini ve operator rollerine birer bildirim oluşturur. COMMIT ETMEZ —
    tetikleyen işlemin transaction'ına dahildir."""
    for role in _URGENT_ORDER_RECIPIENT_ROLES:
        await notification_service.create_notification(
            db,
            company_id=order.company_id,
            notification_type="order_urgent",
            title="Acil sipariş",
            message=f"Acil öncelikli bir sipariş var (adres: {order.delivery_address}).",
            recipient_role=role,
            reference_type="order",
            reference_id=order.id,
        )


async def create_order(
    db: AsyncSession,
    current_user: User,
    *,
    customer_id: uuid.UUID,
    items: list[OrderItemInput],
    priority: OrderPriority,
    note: str | None,
    delivery_address: str | None,
) -> Order:
    """Siparisi ve tum kalemlerini TEK transaction'da olusturur; her kalem
    icin stogu (Faz 13 `apply_stock_movement`, FOR UPDATE kilidiyle) dusurur.

    NOT: `db.begin()` KULLANILMAZ — session zaten (require_permission ->
    get_current_user'in calistirdigi sorgu yuzunden) autobegin ile bir
    transaction'a sahiptir (bkz. Faz 11 notu, customer_service). Bunun yerine
    tum yazmalar yapilir ve TEK bir `db.commit()` ile kapatilir; herhangi bir
    kalemde hata (orn. yetersiz stok) olursa `db.rollback()` ile HICBIR
    kalem/siparis kaydi kalmadan tamamen geri alinir — kismi siparis asla
    olusmaz (bkz. tests/test_order_create_partial_failure.py).
    """
    customer_stmt = apply_tenant_scope(
        select(Customer).where(Customer.id == customer_id), Customer, current_user
    )
    customer = (await db.execute(customer_stmt)).scalar_one_or_none()
    if customer is None:
        raise NotFoundError("Musteri bulunamadi.")

    resolved_address = delivery_address if delivery_address is not None else customer.address
    if not resolved_address:
        raise ValidationError(
            "Teslimat adresi gerekli: musterinin kayitli adresi yok, siparise adres girin."
        )

    order = Order(
        company_id=current_user.company_id,
        customer_id=customer.id,
        status=OrderStatus.NEW,
        priority=priority,
        delivery_address=resolved_address,
        note=note,
    )
    db.add(order)
    await db.flush()  # order.id, OrderItem/StockMovement referansi icin gerekli

    try:
        for item in items:
            product, _ = await stock_service.apply_stock_movement(
                db,
                item.product_id,
                "out",
                item.quantity,
                current_user,
                reference_type="order_fulfillment",
                reference_id=order.id,
            )
            db.add(
                OrderItem(
                    company_id=current_user.company_id,
                    order_id=order.id,
                    product_id=product.id,
                    quantity=item.quantity,
                    unit_price_snapshot=product.sales_price,
                )
            )
        # Faz 22: acil sipariş bildirimi — AYNI transaction'da (sipariş kaydıyla
        # atomik). Yalnız URGENT ise.
        if OrderPriority(order.priority) == OrderPriority.URGENT:
            await _notify_urgent_order(db, order)
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return await _get_order_scoped(db, current_user, order.id)


# Faz 21: Acil siparişler her listede EN ÜSTTE gelmeli (proje tanımı: "Acil
# siparişler teslimat ekranında en üstte görünmelidir"). Enum'un tanım/alfabetik
# sırasına GÜVENME — açık CASE ile URGENT=0 (önce), NORMAL=1 (sonra); ardından
# created_at ASC (FIFO). Bkz. docs/architecture-decisions.md, docs/urgent-order-system.md.
_PRIORITY_SORT_KEY = case((Order.priority == OrderPriority.URGENT.value, 0), else_=1)


async def list_orders(
    db: AsyncSession,
    current_user: User,
    *,
    status: OrderStatus | None = None,
    customer_id: uuid.UUID | None = None,
    priority: OrderPriority | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Order]:
    stmt = apply_tenant_scope(
        select(Order).options(selectinload(Order.items)), Order, current_user
    )
    if status is not None:
        stmt = stmt.where(Order.status == status)
    if customer_id is not None:
        stmt = stmt.where(Order.customer_id == customer_id)
    if priority is not None:
        stmt = stmt.where(Order.priority == priority)
    if created_from is not None:
        stmt = stmt.where(Order.created_at >= created_from)
    if created_to is not None:
        stmt = stmt.where(Order.created_at <= created_to)

    stmt = (
        stmt.order_by(_PRIORITY_SORT_KEY, Order.created_at.asc()).limit(limit).offset(offset)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_order(db: AsyncSession, current_user: User, order_id: uuid.UUID) -> Order:
    return await _get_order_scoped(db, current_user, order_id)


async def update_order(
    db: AsyncSession, current_user: User, order_id: uuid.UUID, payload: OrderUpdateRequest
) -> Order:
    order = await _get_order_scoped(db, current_user, order_id)

    if OrderStatus(order.status) not in EDITABLE_STATUSES:
        # Teslimat sureci baslamis (PREPARING ve sonrasi) bir siparisin adresi
        # degismemeli (bkz. tests/test_order_edit_lock.py).
        raise ConflictError(
            f"'{order.status}' durumundaki bir siparis duzenlenemez; sadece "
            "'new' veya 'confirmed' durumunda adres/not/teslimatci degistirilebilir."
        )

    if payload.delivery_address is not None:
        order.delivery_address = payload.delivery_address
    if payload.note is not None:
        order.note = payload.note
    if payload.deliverer_id is not None:
        order.deliverer_id = payload.deliverer_id

    await db.commit()
    return await _get_order_scoped(db, current_user, order.id)


async def update_order_status(
    db: AsyncSession, current_user: User, order_id: uuid.UUID, target_status: OrderStatus
) -> Order:
    order = await _get_order_scoped(db, current_user, order_id)
    current_status = OrderStatus(order.status)

    # Rol-kapsamlı yetki (teslimatci sahiplik+durum kısıtı) — durum makinesi
    # kontrolünden ÖNCE (yetkisi olmayan biri "gecersiz gecis" değil, 403 almalı).
    _authorize_status_change(current_user, order, current_status, target_status)

    if not is_transition_allowed(current_status, target_status):
        raise ConflictError(
            f"Gecersiz durum gecisi: '{current_status}' -> '{target_status}'."
        )

    try:
        if target_status == OrderStatus.CANCELLED:
            # Siparis olusturulurken (NEW) stok zaten dusulmustu; iptalde her
            # kalem icin stok GERI YUKLENIR (bkz.
            # tests/test_order_cancellation_restores_stock.py).
            for item in order.items:
                await stock_service.apply_stock_movement(
                    db,
                    item.product_id,
                    "in",
                    item.quantity,
                    current_user,
                    reference_type="order_cancellation",
                    reference_id=order.id,
                )
            order.cancelled_at = _now()
        elif target_status == OrderStatus.DELIVERED:
            order.delivered_at = _now()
            # KRITIK ENTEGRASYON (Faz 17): teslimat, AYNI transaction icinde
            # otomatik bir gelir kaydi uretir. Durum degisikligi + gelir kaydi
            # birlikte commit/rollback olur (bkz. docs/finance-management.md).
            await finance_service.record_order_revenue(db, order, current_user)

        order.status = target_status
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return await _get_order_scoped(db, current_user, order.id)


async def assign_deliverer(
    db: AsyncSession, current_user: User, order_id: uuid.UUID, deliverer_id: uuid.UUID
) -> Order:
    """Siparişe teslimatçı atar (require_permission("order.manage") ile korunur).
    Atama, durum geçişinden AYRI bir işlemdir — sipariş NEW iken bile önceden
    (planlama amaçlı) teslimatçı atanabilir.

    Doğrulama (ATLANAMAZ): deliverer_id, AYNI firmada (apply_tenant_scope),
    AKTİF ve rolü 'teslimatci' olan bir kullanıcı olmalı — aksi halde bir sipariş
    yanlışlıkla bir operatöre veya başka firmanın kullanıcısına 'atanabilirdi'."""
    order = await _get_order_scoped(db, current_user, order_id)

    stmt = apply_tenant_scope(
        select(User).options(selectinload(User.role)).where(User.id == deliverer_id),
        User,
        current_user,
    )
    deliverer = (await db.execute(stmt)).scalar_one_or_none()
    if (
        deliverer is None
        or not deliverer.is_active
        or deliverer.role is None
        or deliverer.role.name != RoleName.TESLIMATCI
    ):
        raise ValidationError(
            "Gecersiz teslimatci: ayni firmada, aktif ve 'teslimatci' rolunde bir kullanici olmali."
        )

    order.deliverer_id = deliverer.id
    await db.commit()
    return await _get_order_scoped(db, current_user, order.id)


# Faz 21: Öncelik yalnız terminal durumlarda kilitli. Bu, Faz 14'teki genel
# edit-lock'tan (NEW/CONFIRMED) BİLİNÇLİ olarak daha geniştir — hazırlanırken ya
# da yoldayken bile bir sipariş acil hale getirilip teslimat sırasında öne
# alınabilmelidir (gerçek iş senaryosu, bkz. docs/urgent-order-system.md).
_PRIORITY_LOCKED_STATUSES = (OrderStatus.DELIVERED, OrderStatus.CANCELLED)


async def change_priority(
    db: AsyncSession, current_user: User, order_id: uuid.UUID, priority: OrderPriority
) -> Order:
    """Siparişin önceliğini oluşturulduktan sonra değiştirir
    (require_permission("order.manage") ile korunur). Terminal
    (DELIVERED/CANCELLED) durumlarda ConflictError (409)."""
    order = await _get_order_scoped(db, current_user, order_id)

    if OrderStatus(order.status) in _PRIORITY_LOCKED_STATUSES:
        raise ConflictError(
            f"'{order.status}' durumundaki bir siparisin onceligi degistirilemez "
            "(teslim edilmis veya iptal edilmis siparisler kilitlidir)."
        )

    was_urgent = OrderPriority(order.priority) == OrderPriority.URGENT
    order.priority = priority
    # Faz 22: yalnız NORMAL→URGENT geçişinde bildirim (zaten acil olanı tekrar
    # "acil" yapmak yeni bildirim üretmez).
    if not was_urgent and priority == OrderPriority.URGENT:
        await _notify_urgent_order(db, order)
    await db.commit()
    return await _get_order_scoped(db, current_user, order.id)


async def list_my_deliveries(
    db: AsyncSession,
    current_user: User,
    *,
    include_delivered_today: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[DeliveryOrderResponse]:
    """Teslimatçının 'benim teslimatlarım' görünümü. ÇİFT KATMANLI filtre:
    apply_tenant_scope (firma) VE deliverer_id == current_user.id — biri
    unutulsa/atlansa diğeri güvenlik ağı (bkz. docs/delivery-system.md).
    Varsayılan yalnız OUT_FOR_DELIVERY; include_delivered_today ile bugün teslim
    ettikleri de referans amaçlı eklenir.

    Yanıt ZENGİNLEŞTİRİLİR (müşteri adı/telefon, ürün adları): teslimatçının
    customer.read/product.read izni yoktur, ama kendine atanan siparişlerin
    teslimat bilgilerini görmeye yetkilidir. Zenginleştirme delivery-scoped'tur
    ve teslimatçıya geniş bir okuma yetkisi VERMEZ (bkz.
    docs/mobile-delivery-screen.md)."""
    stmt = apply_tenant_scope(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.deliverer_id == current_user.id),
        Order,
        current_user,
    )

    if include_delivered_today:
        today_start, today_end = _utc_today_bounds()
        stmt = stmt.where(
            or_(
                Order.status == OrderStatus.OUT_FOR_DELIVERY.value,
                and_(
                    Order.status == OrderStatus.DELIVERED.value,
                    Order.delivered_at >= today_start,
                    Order.delivered_at < today_end,
                ),
            )
        )
    else:
        stmt = stmt.where(Order.status == OrderStatus.OUT_FOR_DELIVERY.value)

    stmt = (
        stmt.order_by(_PRIORITY_SORT_KEY, Order.created_at.asc()).limit(limit).offset(offset)
    )
    orders = list((await db.execute(stmt)).scalars().all())
    if not orders:
        return []

    # Müşteri ve ürün adlarını TEK sorguda toplu getir (N+1 yok), tenant-scoped.
    customer_ids = {o.customer_id for o in orders}
    product_ids = {item.product_id for o in orders for item in o.items}

    customers = {
        c.id: c
        for c in (
            await db.execute(
                apply_tenant_scope(
                    select(Customer).where(Customer.id.in_(customer_ids)), Customer, current_user
                )
            )
        ).scalars()
    }
    products = {
        p.id: p
        for p in (
            await db.execute(
                apply_tenant_scope(
                    select(Product).where(Product.id.in_(product_ids)), Product, current_user
                )
            )
        ).scalars()
    }

    result: list[DeliveryOrderResponse] = []
    for order in orders:
        customer = customers.get(order.customer_id)
        result.append(
            DeliveryOrderResponse(
                id=order.id,
                status=order.status,
                priority=order.priority,
                delivery_address=order.delivery_address,
                note=order.note,
                customer_name=customer.full_name if customer else "",
                customer_phone=customer.phone if customer else "",
                items=[
                    DeliveryItem(
                        product_name=(
                            products[item.product_id].name
                            if item.product_id in products
                            else "Bilinmeyen urun"
                        ),
                        quantity=item.quantity,
                    )
                    for item in order.items
                ],
                created_at=order.created_at,
                delivered_at=order.delivered_at,
            )
        )
    return result
