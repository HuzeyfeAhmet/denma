from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class FinanceEntryType(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"


class FinanceEntry(TenantScopedBase):
    """Gelir/gider defter kaydi (immutable). `updated_at` (TenantScopedBase'den
    gelir) KULLANILMAZ — finans kayitlari olusturulduktan sonra ASLA
    duzenlenmez; hatali bir kayit icin ayri bir ters/duzeltme (storno) kaydi
    girilir (muhasebe pratigi, bkz. docs/finance-management.md).

    Bir siparis DELIVERED olunca otomatik bir "order_revenue" gelir kaydi
    olusur (services/finance_service.record_order_revenue). Ayni siparisin iki
    kez gelir uretmesini onlemek icin (company_id, reference_type, reference_id)
    uzerinde KISMI unique index vardir (bkz. ADR-034).
    """

    __tablename__ = "finance_entries"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_finance_entries_amount_positive"),
        Index(
            "uq_finance_entries_reference",
            "company_id",
            "reference_type",
            "reference_id",
            unique=True,
            postgresql_where=text("reference_type IS NOT NULL"),
        ),
    )

    entry_type: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    # Yon entry_type ile belirlenir; amount her zaman pozitif (Numeric/Decimal,
    # asla float — ADR-025).
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # created_at'ten farkli: bir gider dunun tarihiyle de girilebilir.
    entry_date: Mapped[date] = mapped_column(
        Date, nullable=False, server_default=func.current_date()
    )
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    # Otomatik kayitlar icin generic referans (orn. reference_type="order").
    reference_type: Mapped[str | None] = mapped_column(String, nullable=True)
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
