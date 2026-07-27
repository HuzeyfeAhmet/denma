from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CustomerCreateRequest(BaseModel):
    full_name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    address: str | None = None
    neighborhood: str | None = None
    notes: str | None = None


class CustomerUpdateRequest(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    address: str | None = None
    neighborhood: str | None = None
    notes: str | None = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    full_name: str
    phone: str
    subscriber_number: str | None
    address: str | None
    neighborhood: str | None
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SubscriberNumberUpdateRequest(BaseModel):
    # None gonderilirse mevcut abone numarasi KALDIRILIR (bkz.
    # docs/subscriber-system.md). Alan zorunludur — govdede hic gonderilmemesi
    # ile acikca null gonderilmesi ayni anlama gelir, ikisi de kaldirir.
    subscriber_number: str | None = Field(default=None)
    force_reassign: bool = False


class SubscriberHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subscriber_number: str
    customer_id: uuid.UUID | None
    action: str
    previous_customer_id: uuid.UUID | None
    changed_by_user_id: uuid.UUID
    note: str | None
    created_at: datetime


class CustomerSummaryResponse(BaseModel):
    # Türetilmiş özet (sorgu zamanında hesaplanır, ADR-023). Faz 19.5'te eklendi.
    customer_id: uuid.UUID
    total_order_count: int
    last_order_date: datetime | None
    favorite_product_name: str | None
