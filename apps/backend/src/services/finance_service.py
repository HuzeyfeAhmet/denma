from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.tenant import apply_tenant_scope
from src.models.finance_entry import FinanceEntry, FinanceEntryType
from src.models.order import Order
from src.models.user import User
from src.schemas.finance import CashBalanceResponse, FinanceSummaryResponse

ORDER_REVENUE_CATEGORY = "order_revenue"


def _q(value: Decimal | int) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"))


def _today() -> date:
    # UTC gun siniri — sistemin geri kalaniyla (created_at/delivered_at UTC,
    # Dashboard'un UTC "bugun" hesabi, Faz 16) TUTARLI. date.today() sunucu
    # yerel saat dilimini kullanirdi ve gece yarisi civari UTC'yle caplasirdi.
    # Firma-yerel gun siniri ileri bir istir (henuz firma timezone ayari yok,
    # bkz. docs/finance-management.md).
    return datetime.now(timezone.utc).date()


async def create_manual_entry(
    db: AsyncSession,
    current_user: User,
    *,
    entry_type: Literal["income", "expense"],
    category: str,
    amount: Decimal,
    entry_date: date | None,
    description: str | None,
) -> FinanceEntry:
    """Manuel gelir/gider kaydı. reference_type/reference_id her zaman None —
    bunlar yalnız otomatik (sipariş) kayıtlar içindir."""
    entry = FinanceEntry(
        company_id=current_user.company_id,
        entry_type=entry_type,
        category=category,
        amount=amount,
        entry_date=entry_date or _today(),
        description=description,
        created_by_user_id=current_user.id,
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


async def record_order_revenue(
    db: AsyncSession, order: Order, current_user: User
) -> FinanceEntry | None:
    """Bir sipariş DELIVERED olunca otomatik gelir kaydı üretir.

    Bu fonksiyon KENDİ transaction'ını AÇMAZ/COMMIT ETMEZ — çağıran
    (order_service.update_order_status) durum değişikliği ile bu kaydı AYNI
    transaction'da commit eder (Faz 13 apply_stock_movement deseniyle aynı).
    Çifte kayıt, (company_id, reference_type, reference_id) kısmi unique
    index'i ile veritabanı seviyesinde de engellenir (ADR-034).

    `order.items` çağıran tarafından yüklenmiş olmalıdır (selectinload)."""
    total = sum(
        (item.unit_price_snapshot * item.quantity for item in order.items), Decimal("0")
    )
    if total <= 0:
        # amount > 0 check constraint'i var; sıfır tutarlı bir sipariş için
        # (örn. tüm ürünler ücretsiz) gelir kaydı oluşturmaya gerek yok.
        return None

    entry = FinanceEntry(
        company_id=current_user.company_id,
        entry_type=FinanceEntryType.INCOME,
        category=ORDER_REVENUE_CATEGORY,
        amount=total,
        entry_date=_today(),
        description=f"Siparis #{order.id} teslimati",
        reference_type="order",
        reference_id=order.id,
        created_by_user_id=current_user.id,
    )
    db.add(entry)
    return entry


async def list_entries(
    db: AsyncSession,
    current_user: User,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    entry_type: str | None = None,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[FinanceEntry]:
    stmt = apply_tenant_scope(select(FinanceEntry), FinanceEntry, current_user)
    if date_from is not None:
        stmt = stmt.where(FinanceEntry.entry_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(FinanceEntry.entry_date <= date_to)
    if entry_type is not None:
        stmt = stmt.where(FinanceEntry.entry_type == entry_type)
    if category is not None:
        stmt = stmt.where(FinanceEntry.category == category)
    stmt = stmt.order_by(FinanceEntry.entry_date.desc(), FinanceEntry.created_at.desc()).limit(
        limit
    ).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_finance_summary(
    db: AsyncSession,
    current_user: User,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
) -> FinanceSummaryResponse:
    """Dönem özetini SORGU ZAMANINDA hesaplar (denormalize değil). total_sales
    yalnız order_revenue kategorisini, total_income TÜM gelir kategorilerini
    kapsar (fark için bkz. docs/finance-management.md)."""
    income_amount = case(
        (FinanceEntry.entry_type == FinanceEntryType.INCOME.value, FinanceEntry.amount), else_=0
    )
    expense_amount = case(
        (FinanceEntry.entry_type == FinanceEntryType.EXPENSE.value, FinanceEntry.amount), else_=0
    )
    sales_amount = case(
        (FinanceEntry.category == ORDER_REVENUE_CATEGORY, FinanceEntry.amount), else_=0
    )

    stmt = apply_tenant_scope(
        select(
            func.coalesce(func.sum(income_amount), 0),
            func.coalesce(func.sum(expense_amount), 0),
            func.coalesce(func.sum(sales_amount), 0),
        ).select_from(FinanceEntry),
        FinanceEntry,
        current_user,
    )
    if date_from is not None:
        stmt = stmt.where(FinanceEntry.entry_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(FinanceEntry.entry_date <= date_to)

    total_income, total_expense, total_sales = (await db.execute(stmt)).one()
    total_income, total_expense, total_sales = _q(total_income), _q(total_expense), _q(total_sales)
    return FinanceSummaryResponse(
        total_income=total_income,
        total_expense=total_expense,
        total_sales=total_sales,
        net=total_income - total_expense,
    )


async def get_cash_balance(
    db: AsyncSession, current_user: User, *, as_of_date: date | None = None
) -> CashBalanceResponse:
    """Kasa = TÜM ZAMANLARIN kümülatif net bakiyesi (SUM(income) - SUM(expense)).
    Dönemsel DEĞİLDİR — gerçek nakit pozisyonunu temsil eder. as_of_date
    verilirse o tarihe (dahil) kadarki bakiye."""
    # entry_type'i AÇIKÇA eşleştir (get_finance_summary ile TUTARLI): beklenm/
    # tanımsız bir entry_type (örn. ileride eklenecek bir tür) sessizce gider
    # sayılmasın — her iki fonksiyon da bilinmeyen türü 0 katkı kabul eder.
    signed_amount = case(
        (FinanceEntry.entry_type == FinanceEntryType.INCOME.value, FinanceEntry.amount),
        (FinanceEntry.entry_type == FinanceEntryType.EXPENSE.value, -FinanceEntry.amount),
        else_=0,
    )
    stmt = apply_tenant_scope(
        select(func.coalesce(func.sum(signed_amount), 0)).select_from(FinanceEntry),
        FinanceEntry,
        current_user,
    )
    if as_of_date is not None:
        stmt = stmt.where(FinanceEntry.entry_date <= as_of_date)

    balance = (await db.execute(stmt)).scalar_one()
    return CashBalanceResponse(balance=_q(balance), as_of_date=as_of_date)
