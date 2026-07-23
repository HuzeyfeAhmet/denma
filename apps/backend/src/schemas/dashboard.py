from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class LowStockProduct(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    stock_quantity: int
    min_stock_level: int


class DashboardSummary(BaseModel):
    todays_order_count: int
    pending_order_count: int
    todays_delivered_count: int
    # Ciro Numeric/Decimal — asla float (bkz. ADR-025). JSON'da "1250.00"
    # string olarak taşınır.
    todays_revenue: Decimal
    low_stock_products: list[LowStockProduct]
    active_deliveries_count: int
