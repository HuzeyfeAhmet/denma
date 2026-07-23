from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.tenant import apply_tenant_scope
from src.models.order import Order, OrderStatus
from src.models.order_item import OrderItem
from src.models.product import Product
from src.models.user import User
from src.schemas.dashboard import DashboardSummary, LowStockProduct

_LOW_STOCK_LIMIT = 10

# "Bekleyen" siparis: henuz sonlanmamis (teslim/iptal olmamis) tum durumlar.
# Tarihe bakilmaz — birikmis siparisler de bekliyordur.
_PENDING_STATUSES = (
    OrderStatus.NEW.value,
    OrderStatus.CONFIRMED.value,
    OrderStatus.PREPARING.value,
    OrderStatus.OUT_FOR_DELIVERY.value,
)


def _today_bounds() -> tuple[datetime, datetime]:
    """Bugunun [baslangic, bitis) UTC siniri. NOT: Gun siniri UTC'ye gore
    hesaplanir; firma-yerel saat dilimine gore gun siniri ileri bir
    rafineleştirmedir (henuz firma timezone ayari yok, bkz. docs/dashboard.md)."""
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


async def get_summary(db: AsyncSession, current_user: User) -> DashboardSummary:
    """Dashboard ozet kartlarini SORGU ZAMANINDA hesaplar — hicbir yeni
    tablo/denormalize alan yok (Faz 10/12 prensibiyle tutarli). Tum sorgular
    apply_tenant_scope ile firma-kapsamli."""
    today_start, today_end = _today_bounds()

    # 1) Durum bazli sayimlar — TEK sorgu (GROUP BY status). Hem "bekleyen"
    #    hem "aktif teslimat" bundan turetilir.
    status_rows = (
        await db.execute(
            apply_tenant_scope(
                select(Order.status, func.count()).group_by(Order.status),
                Order,
                current_user,
            )
        )
    ).all()
    status_counts = {status: count for status, count in status_rows}
    pending_order_count = sum(status_counts.get(s, 0) for s in _PENDING_STATUSES)
    active_deliveries_count = status_counts.get(OrderStatus.OUT_FOR_DELIVERY.value, 0)

    # 2) Bugun olusturulan siparisler (tum durumlar).
    todays_order_count = (
        await db.execute(
            apply_tenant_scope(
                select(func.count())
                .select_from(Order)
                .where(Order.created_at >= today_start, Order.created_at < today_end),
                Order,
                current_user,
            )
        )
    ).scalar_one()

    # 3) Bugun teslim edilenler (delivered_at bugun).
    todays_delivered_count = (
        await db.execute(
            apply_tenant_scope(
                select(func.count())
                .select_from(Order)
                .where(
                    Order.status == OrderStatus.DELIVERED.value,
                    Order.delivered_at >= today_start,
                    Order.delivered_at < today_end,
                ),
                Order,
                current_user,
            )
        )
    ).scalar_one()

    # 4) Bugunku ciro — bugun teslim edilen siparislerin kalemleri uzerinden
    #    SUM(quantity * unit_price_snapshot). Numeric/Decimal (asla float),
    #    ve GUNCEL Product.sales_price degil, siparis anindaki SNAPSHOT (ADR-029).
    revenue = (
        await db.execute(
            apply_tenant_scope(
                select(
                    func.coalesce(
                        func.sum(OrderItem.quantity * OrderItem.unit_price_snapshot),
                        0,
                    )
                )
                .select_from(OrderItem)
                .join(Order, OrderItem.order_id == Order.id)
                .where(
                    Order.status == OrderStatus.DELIVERED.value,
                    Order.delivered_at >= today_start,
                    Order.delivered_at < today_end,
                ),
                OrderItem,
                current_user,
            )
        )
    ).scalar_one()
    todays_revenue = Decimal(revenue).quantize(Decimal("0.01"))

    # 5) Dusuk stoklu urunler (Faz 12 mantigi) — kart icin ilk 10.
    low_stock_rows = (
        await db.execute(
            apply_tenant_scope(
                select(Product)
                .where(
                    Product.is_active.is_(True),
                    Product.stock_quantity <= Product.min_stock_level,
                )
                .order_by(Product.name)
                .limit(_LOW_STOCK_LIMIT),
                Product,
                current_user,
            )
        )
    ).scalars().all()
    low_stock_products = [LowStockProduct.model_validate(p) for p in low_stock_rows]

    return DashboardSummary(
        todays_order_count=todays_order_count,
        pending_order_count=pending_order_count,
        todays_delivered_count=todays_delivered_count,
        todays_revenue=todays_revenue,
        low_stock_products=low_stock_products,
        active_deliveries_count=active_deliveries_count,
    )
