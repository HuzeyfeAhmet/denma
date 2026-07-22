from __future__ import annotations

from sqlalchemy import Boolean, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class Category(TenantScopedBase):
    """Opsiyonel urun kategorisi. Bir urunun kategorisi olmak zorunda degil
    (bkz. models/product.py, Product.category_id nullable)."""

    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("company_id", "name", name="uq_categories_company_id_name"),
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
