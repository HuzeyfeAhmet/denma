from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FinanceEntryCreateRequest(BaseModel):
    entry_type: Literal["income", "expense"]
    category: str = Field(min_length=1)
    amount: Decimal = Field(gt=0)
    # None ise bugün kullanılır. Geçmiş tarihli gider girişine izin verilir
    # (örn. dün alınan yakıt faturası bugün girilir).
    entry_date: date | None = None
    description: str | None = None
    # reference_type/reference_id BİLEREK yok — bunlar yalnız otomatik
    # (sipariş geliri) kayıtlar içindir, dış API'den girilmez.


class FinanceEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    entry_type: str
    category: str
    amount: Decimal
    entry_date: date
    description: str | None
    reference_type: str | None
    reference_id: uuid.UUID | None
    created_by_user_id: uuid.UUID
    created_at: datetime


class FinanceSummaryResponse(BaseModel):
    total_income: Decimal
    total_expense: Decimal
    total_sales: Decimal
    net: Decimal


class CashBalanceResponse(BaseModel):
    balance: Decimal
    as_of_date: date | None
