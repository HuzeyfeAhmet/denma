from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=1)
    category_id: uuid.UUID | None = None
    sales_price: Decimal = Field(ge=0)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    min_stock_level: int = Field(default=0, ge=0)
    # stock_quantity BILEREK burada YOK — her urun 0 ile baslar, servis
    # katmani asla client input'undan stock_quantity okumaz.


class ProductUpdateRequest(BaseModel):
    # NOT: stock_quantity BILEREK burada YOK — bu fazda salt-okunurdur (bkz.
    # docs/product-management.md). Faz 13'te StockMovement uzerinden,
    # ayri bir transaction'li hareket kaydiyla guncellenecektir.
    name: str | None = None
    category_id: uuid.UUID | None = None
    sales_price: Decimal | None = Field(default=None, ge=0)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    min_stock_level: int | None = Field(default=None, ge=0)


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    name: str
    category_id: uuid.UUID | None
    is_active: bool
    sales_price: Decimal
    purchase_price: Decimal | None
    stock_quantity: int
    min_stock_level: int
    created_at: datetime
    updated_at: datetime
