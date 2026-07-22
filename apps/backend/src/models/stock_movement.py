from __future__ import annotations

import uuid
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class StockMovementType(StrEnum):
    IN = "in"
    OUT = "out"


class StockMovement(TenantScopedBase):
    """Bir urunun stok giris/cikis hareketlerinin degismez denetim izi
    (audit trail) — Faz 11'deki SubscriberNumberHistory ile ayni felsefe.

    `updated_at` (TenantScopedBase'den gelir) bu tabloda anlamsizdir ve
    KULLANILMAZ — kayitlar asla degistirilmez, sadece eklenir.

    `Product.stock_quantity`'yi guncellemenin TEK mesru yolu
    services/stock_service.py::record_stock_movement()'tir; bu fonksiyon
    her guncellemeyle birlikte burada bir kayit da yazar (bkz.
    docs/stock-management.md).
    """

    __tablename__ = "stock_movements"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_stock_movements_quantity_positive"),)

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id"), nullable=False
    )
    movement_type: Mapped[str] = mapped_column(String, nullable=False)
    # Yon movement_type ile belirtilir; quantity her zaman pozitiftir.
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    new_quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    # Generic referans cifti — Order tablosuna dogrudan FK verilmez, cunku
    # Order modeli henuz yok (Faz 14). Bkz. docs/architecture-decisions.md
    # "Stok Hareketi Referans Tasarimi" ADR'i.
    reference_type: Mapped[str | None] = mapped_column(String, nullable=True)
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    note: Mapped[str | None] = mapped_column(String, nullable=True)
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
