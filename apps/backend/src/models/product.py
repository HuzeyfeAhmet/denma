# ONEMLI: stock_quantity bu modelde sadece "mevcut durumun onbellegi"dir.
# Gercek stok hareketleri (giris/cikis) Faz 13'teki StockMovement tablosunda
# tutulur ve stock_quantity'yi SADECE o servis katmani, transaction icinde
# gunceller. Bu alana asla dogrudan API'den yazma izni verilmez (bkz.
# schemas/product.py::ProductUpdateRequest — bu alan orada hic tanimli degil,
# services/product_service.py::update_product — bu fonksiyon stock_quantity'yi
# hicbir sekilde okumaz/yazmaz).

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class Product(TenantScopedBase):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("company_id", "name", name="uq_products_company_id_name"),
        CheckConstraint("sales_price >= 0", name="ck_products_sales_price_non_negative"),
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("categories.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    # Para alanlari ASLA Float degil — Numeric(10,2)/Decimal (bkz. ADR
    # "Para Alanlari Icin Numeric/Decimal Kullanimi"). Float, ondalik
    # yuvarlama hatalarina yol acar (0.1 + 0.2 != 0.3 problemi); bir
    # ticaret sisteminde bu kabul edilemez.
    sales_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    purchase_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    # SADECE OKUNUR (bu fazda) — yukaridaki modul yorumuna bakin.
    stock_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    # Duzenlenebilir: urunun statik bir ozelligi (uyari esigi), stok hareketi degil.
    min_stock_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
