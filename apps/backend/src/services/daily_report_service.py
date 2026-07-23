from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.tenant import apply_tenant_scope
from src.models.daily_report import DailyReport
from src.models.order import Order, OrderStatus
from src.models.product import Product
from src.models.user import User
from src.services import finance_service


def _utc_day_bounds(report_date: date) -> tuple[datetime, datetime]:
    """report_date'in [başlangıç, bitiş) UTC datetime sınırı. Gün sınırı UTC'ye
    göre — sistemin geri kalanıyla (finance _today, Dashboard, created_at/
    delivered_at UTC) tutarlı (bkz. docs/daily-report.md)."""
    start = datetime(report_date.year, report_date.month, report_date.day, tzinfo=timezone.utc)
    return start, start + timedelta(days=1)


async def _count_orders(db: AsyncSession, current_user: User, *conditions) -> int:
    stmt = apply_tenant_scope(
        select(func.count()).select_from(Order).where(*conditions), Order, current_user
    )
    return (await db.execute(stmt)).scalar_one()


async def generate_daily_report(
    db: AsyncSession, current_user: User, report_date: date
) -> DailyReport:
    """Gün sonu raporunu oluşturur/yeniden oluşturur (upsert) — o günün sipariş
    sayıları, finans özeti ve o ANDAKI stok görüntüsü tek bir dondurulmuş
    kayıtta saklanır. Finans mantığı Faz 17'den TEKRAR KULLANILIR (kopyalanmaz).
    """
    day_start, day_end = _utc_day_bounds(report_date)

    total_order_count = await _count_orders(
        db, current_user, Order.created_at >= day_start, Order.created_at < day_end
    )
    delivered_order_count = await _count_orders(
        db,
        current_user,
        Order.status == OrderStatus.DELIVERED.value,
        Order.delivered_at >= day_start,
        Order.delivered_at < day_end,
    )
    cancelled_order_count = await _count_orders(
        db,
        current_user,
        Order.status == OrderStatus.CANCELLED.value,
        Order.cancelled_at >= day_start,
        Order.cancelled_at < day_end,
    )

    # Faz 17 finans özetini AYNEN tekrar kullan (DRY) — o günün gelir/gider/ciro.
    summary = await finance_service.get_finance_summary(
        db, current_user, date_from=report_date, date_to=report_date
    )

    # Rapor ANINDAKI aktif stok — donmuş JSONB görüntüsü (tarihe bağlı değil).
    products = (
        await db.execute(
            apply_tenant_scope(
                select(Product).where(Product.is_active.is_(True)).order_by(Product.name),
                Product,
                current_user,
            )
        )
    ).scalars().all()
    remaining_stock_snapshot = [
        {
            "product_id": str(p.id),
            "product_name": p.name,
            "stock_quantity": p.stock_quantity,
        }
        for p in products
    ]

    # Upsert: aynı (company_id, report_date) varsa üzerine yaz, yoksa oluştur.
    existing = (
        await db.execute(
            apply_tenant_scope(
                select(DailyReport).where(DailyReport.report_date == report_date),
                DailyReport,
                current_user,
            )
        )
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if existing is None:
        report = DailyReport(
            company_id=current_user.company_id,
            report_date=report_date,
            total_order_count=total_order_count,
            delivered_order_count=delivered_order_count,
            cancelled_order_count=cancelled_order_count,
            total_sales=summary.total_sales,
            total_income=summary.total_income,
            total_expense=summary.total_expense,
            net=summary.net,
            remaining_stock_snapshot=remaining_stock_snapshot,
            generated_at=now,
            generated_by_user_id=current_user.id,
        )
        db.add(report)
    else:
        report = existing
        report.total_order_count = total_order_count
        report.delivered_order_count = delivered_order_count
        report.cancelled_order_count = cancelled_order_count
        report.total_sales = summary.total_sales
        report.total_income = summary.total_income
        report.total_expense = summary.total_expense
        report.net = summary.net
        report.remaining_stock_snapshot = remaining_stock_snapshot
        report.generated_at = now
        report.generated_by_user_id = current_user.id

    await db.commit()
    await db.refresh(report)
    return report


async def get_daily_report(
    db: AsyncSession, current_user: User, report_date: date
) -> DailyReport | None:
    stmt = apply_tenant_scope(
        select(DailyReport).where(DailyReport.report_date == report_date),
        DailyReport,
        current_user,
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_daily_reports(
    db: AsyncSession,
    current_user: User,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[DailyReport]:
    stmt = apply_tenant_scope(select(DailyReport), DailyReport, current_user)
    if date_from is not None:
        stmt = stmt.where(DailyReport.report_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(DailyReport.report_date <= date_to)
    stmt = stmt.order_by(DailyReport.report_date.desc()).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())
