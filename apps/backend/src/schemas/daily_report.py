from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class StockSnapshotItem(BaseModel):
    product_id: uuid.UUID
    product_name: str
    stock_quantity: int


class DailyReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    report_date: date
    total_order_count: int
    delivered_order_count: int
    cancelled_order_count: int
    total_sales: Decimal
    total_income: Decimal
    total_expense: Decimal
    net: Decimal
    remaining_stock_snapshot: list[StockSnapshotItem]
    generated_at: datetime
    generated_by_user_id: uuid.UUID
    created_at: datetime
