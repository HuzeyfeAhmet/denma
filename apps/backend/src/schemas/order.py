from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from src.core.order_state_machine import allowed_next_statuses as _allowed_next_statuses
from src.models.order import OrderPriority, OrderStatus


class OrderItemInput(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(gt=0)


class OrderCreateRequest(BaseModel):
    customer_id: uuid.UUID
    items: list[OrderItemInput] = Field(min_length=1)
    priority: OrderPriority = OrderPriority.NORMAL
    note: str | None = None
    # None ise musterinin kayitli adresi kullanilir (bkz.
    # docs/order-management.md, ADR "Siparis Anlik Goruntusu").
    delivery_address: str | None = None


class OrderUpdateRequest(BaseModel):
    # Sadece status NEW veya CONFIRMED iken uygulanabilir (bkz.
    # core/order_state_machine.py::EDITABLE_STATUSES) — servis katmani
    # bunu zorlar, burada sadece alanlar tanimlidir.
    delivery_address: str | None = None
    note: str | None = None
    deliverer_id: uuid.UUID | None = None


class OrderStatusUpdateRequest(BaseModel):
    status: OrderStatus


class AssignDelivererRequest(BaseModel):
    deliverer_id: uuid.UUID


class OrderPriorityUpdateRequest(BaseModel):
    # Faz 21: sipariş oluşturulduktan SONRA aciliyet değiştirme. Servis katmanı,
    # terminal (DELIVERED/CANCELLED) durumlarda değişikliği engeller — Faz 14'teki
    # genel edit-lock'tan bilinçli olarak daha geniş (bkz. docs/urgent-order-system.md).
    priority: OrderPriority


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    quantity: int
    unit_price_snapshot: Decimal
    line_total: Decimal
    created_at: datetime


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    customer_id: uuid.UUID
    status: str
    priority: str
    delivery_address: str
    note: str | None
    deliverer_id: uuid.UUID | None
    created_via: str
    delivered_at: datetime | None
    cancelled_at: datetime | None
    items: list[OrderItemResponse] = []
    created_at: datetime
    updated_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def allowed_next_statuses(self) -> list[OrderStatus]:
        # Durum makinesi mantigi TEK yerde (core/order_state_machine.py) tanimli;
        # burada sadece turetilir. Frontend bunu okur, kendi kopyasini tutmaz.
        return _allowed_next_statuses(OrderStatus(self.status))


class DeliveryItem(BaseModel):
    product_name: str
    quantity: int


class DeliveryOrderResponse(BaseModel):
    """Teslimatçının mobil ekranı (Faz 20) için ZENGİNLEŞTİRİLMİŞ sipariş görünümü.

    Teslimatçının customer.read/product.read izni YOKTUR; bu yüzden müşteri adı/
    telefon ve ürün adları burada (delivery-scoped, yani yalnız kendine atanan
    siparişler için) sunucu tarafında zenginleştirilir — teslimatçıya geniş bir
    okuma yetkisi VERMEDEN (bkz. docs/mobile-delivery-screen.md)."""

    id: uuid.UUID
    status: str
    priority: str
    delivery_address: str
    note: str | None
    customer_name: str
    customer_phone: str
    items: list[DeliveryItem]
    created_at: datetime
    delivered_at: datetime | None
