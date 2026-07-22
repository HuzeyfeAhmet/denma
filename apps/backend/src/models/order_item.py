from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base_model import TenantScopedBase

if TYPE_CHECKING:
    from src.models.order import Order


class OrderItem(TenantScopedBase):
    """Siparis kalemi. `updated_at` (TenantScopedBase'den gelir) bu tabloda
    anlamsizdir ve KULLANILMAZ — kalemler olusturulduktan sonra degismez;
    degisiklik gerekiyorsa siparis iptal edilip yeniden olusturulur (bu
    fazda kalem duzenleme yok).

    `unit_price_snapshot`: siparis anindaki Product.sales_price'in kopyasi.
    Urunun fiyati daha sonra degisse bile bu deger sabit kalir — Faz 12'de
    birakilan fiyat-referans AÇIK KARARinin cevabidir (bkz.
    docs/architecture-decisions.md, docs/order-management.md).

    `line_total` veritabaninda AYRI BIR SUTUN OLARAK TUTULMAZ — tutarsizlik
    riski (quantity/unit_price_snapshot degisirse line_total'in senkron
    kalmasi gerekirdi). Tek dogruluk kaynagi quantity ve unit_price_snapshot'tir;
    `line_total` asagidaki property ile HER ZAMAN hesaplanir.
    """

    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),)

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_snapshot: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")

    @property
    def line_total(self) -> Decimal:
        return self.unit_price_snapshot * self.quantity
