from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import DateTime, Date, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class DailyReport(TenantScopedBase):
    """Gün sonu raporu — "dondurulmuş" bir kayıt (Dashboard'un aksine, Faz 16).

    Dashboard her açılışta CANLI hesaplar; DailyReport ise "kapatıldığı" andaki
    rakamları SAKLAR (muhasebede günün kasasının kapatılması gibi). Aynı gün
    birden çok kez kapatılabilir — her seferinde mevcut kayıt üzerine yazılır
    (upsert, versiyonlama yok — bkz. ADR-035, docs/daily-report.md).

    `remaining_stock_snapshot` tarihe bağlı DEĞİLDİR: rapor oluşturulduğu andaki
    aktif envanterin donmuş görüntüsüdür; sonradan stok değişse bile bu snapshot
    değişmez (bkz. tests/test_daily_report_stock_snapshot.py).
    """

    __tablename__ = "daily_reports"
    __table_args__ = (
        UniqueConstraint("company_id", "report_date", name="uq_daily_reports_company_id_date"),
    )

    report_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_order_count: Mapped[int] = mapped_column(Integer, nullable=False)
    delivered_order_count: Mapped[int] = mapped_column(Integer, nullable=False)
    cancelled_order_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # Para alanları Numeric/Decimal — asla float (ADR-025).
    total_sales: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_income: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_expense: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    net: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # [{"product_id": "...", "product_name": "...", "stock_quantity": N}, ...]
    remaining_stock_snapshot: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    generated_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
