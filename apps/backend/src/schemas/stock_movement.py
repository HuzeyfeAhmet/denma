from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StockMovementCreateRequest(BaseModel):
    # reference_type/reference_id BILEREK burada YOK — bu alanlar sadece Faz
    # 14'un ic servis cagrisi icindir (orn. siparis karsilama), dis API'den
    # gonderilemez; aksi halde biri sahte bir reference_id ile gecmisi
    # kirletebilirdi (bkz. docs/stock-management.md). Bu endpoint'ten gelen
    # her hareket her zaman reference_type="manual" olarak kaydedilir.
    movement_type: Literal["in", "out"]
    quantity: int = Field(gt=0)
    note: str | None = None


class StockMovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    product_id: uuid.UUID
    movement_type: str
    quantity: int
    previous_quantity: int
    new_quantity: int
    reference_type: str | None
    reference_id: uuid.UUID | None
    note: str | None
    changed_by_user_id: uuid.UUID
    created_at: datetime
