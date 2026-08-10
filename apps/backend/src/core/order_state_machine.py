from __future__ import annotations

from src.models.order import OrderStatus

# Bir siparisin hangi durumdan hangi durum(lar)a gecebilecegini tanimlar.
# Bkz. docs/order-management.md'deki durum diyagrami. DELIVERED/CANCELLED
# terminal durumlardir — bunlardan baska hicbir duruma gecis yapilamaz.
#
# ESNEK/OPSIYONEL HAZIRLIK (ADR-042, kullanici talebi): eski zorunlu
# NEW->CONFIRMED->PREPARING zinciri kaldirildi. Artik "onaylandi" (confirmed)
# durumu YOK; yeni bir siparis dogrudan "Yolda"ya gecebilir, "Hazirlanacak"
# (preparing) yalniz gerektiginde (istisnai durumlar) secilir.
ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.NEW: {OrderStatus.PREPARING, OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED, OrderStatus.CANCELLED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}

# Siparis PREPARING veya sonrasindaysa adres/not/deliverer_id artik
# duzenlenemez (teslimat/hazirlik sureci baslamis bir siparisin adresi
# degismemeli — bkz. docs/order-management.md, PATCH /orders/{id}). "confirmed"
# kaldirildigindan yalniz NEW duzenlenebilir.
EDITABLE_STATUSES: set[OrderStatus] = {OrderStatus.NEW}

# `allowed_next_statuses()` ciktisinin UI'da (durum butonlari) tutarli sirada
# gorunmesi icin kanonik siralama: ileri-ilerleme once, iptal en sonda. Set'in
# kendi siralamasi deterministik olmadigi icin bu gereklidir.
_STATUS_ORDER: list[OrderStatus] = [
    OrderStatus.PREPARING,
    OrderStatus.OUT_FOR_DELIVERY,
    OrderStatus.DELIVERED,
    OrderStatus.CANCELLED,
]


def is_transition_allowed(current: OrderStatus, target: OrderStatus) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())


def allowed_next_statuses(current: OrderStatus) -> list[OrderStatus]:
    """Bir siparisin mevcut durumundan gecebilecegi durumlarin, UI icin
    deterministik sirali listesi. Frontend durum makinesini KENDI BASINA
    tekrar tanimlamaz; backend'in bu ciktisini kullanir (DRY, bkz.
    docs/frontend-architecture.md)."""
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    return [status for status in _STATUS_ORDER if status in allowed]
