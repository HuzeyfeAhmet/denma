from __future__ import annotations

from src.models.order import OrderStatus

# Bir siparisin hangi durumdan hangi durum(lar)a gecebilecegini tanimlar.
# Bkz. docs/order-management.md'deki durum diyagrami. DELIVERED/CANCELLED
# terminal durumlardir — bunlardan baska hicbir duruma gecis yapilamaz.
ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.NEW: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED, OrderStatus.CANCELLED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}

# Siparis PREPARING veya sonrasindaysa adres/not/deliverer_id artik
# duzenlenemez (teslimat sureci baslamis bir siparisin adresi degismemeli —
# bkz. docs/order-management.md, PATCH /orders/{id}).
EDITABLE_STATUSES: set[OrderStatus] = {OrderStatus.NEW, OrderStatus.CONFIRMED}


def is_transition_allowed(current: OrderStatus, target: OrderStatus) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())
