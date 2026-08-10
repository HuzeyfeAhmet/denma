from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base_model import TenantScopedBase

if TYPE_CHECKING:
    from src.models.order_item import OrderItem


class OrderStatus(StrEnum):
    # ADR-042: "confirmed" (Onaylandı) kaldırıldı — esnek/opsiyonel hazırlık
    # akışı (Yeni → {Hazırlanacak (ops.) / Yolda} → Teslim). Eski confirmed
    # kayıtları migration ile 'new'e taşınır.
    NEW = "new"
    PREPARING = "preparing"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class OrderPriority(StrEnum):
    NORMAL = "normal"
    URGENT = "urgent"


class OrderCreatedVia(StrEnum):
    PANEL = "panel"
    PHONE_AI = "phone_ai"


class Order(TenantScopedBase):
    """Siparis basligi. `delivery_address`, siparis anindaki musteri adresinin
    bir SNAPSHOT'idir — musterinin adresi sonradan degisse bile bu deger
    sabit kalir (bkz. docs/architecture-decisions.md "Siparis Anlik Goruntusu
    — Adres ve Fiyat" ADR'i, docs/order-management.md).

    `deliverer_id` alani bu fazda sadece semada var — atama mantigi/arayuzu
    Faz 19'da kurulacak (bkz. docs/phase-plan.md Faz 19 notu).
    """

    __tablename__ = "orders"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String, nullable=False, default=OrderStatus.NEW, server_default=OrderStatus.NEW
    )
    priority: Mapped[str] = mapped_column(
        String, nullable=False, default=OrderPriority.NORMAL, server_default=OrderPriority.NORMAL
    )
    # Musterinin o anki adresinden KOPYALANIR (Bolum 3.1) — istenirse
    # siparis olusturulurken farkli bir adres de girilebilir.
    delivery_address: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    deliverer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    created_via: Mapped[str] = mapped_column(
        String, nullable=False, default=OrderCreatedVia.PANEL, server_default=OrderCreatedVia.PANEL
    )
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order")
