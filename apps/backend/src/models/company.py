from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base_model import Base

if TYPE_CHECKING:
    from src.models.user import User


class Company(Base):
    """Kiraci sinirinin kendisi; bir kiraciya ait bir veri DEGILDIR.

    Bu yuzden TenantMixin bu modele KASITLI olarak uygulanmaz (company_id
    alani yoktur) — bkz. docs/data-model.md "Company Istisnasi" ve CLAUDE.md
    "Multi-Tenant Guvenlik Kurali".
    """

    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String, nullable=False)
    # URL-uyumlu, global unique kimlik; login sirasinda firma kapsamlamasi icin
    # kullanilir (bkz. ADR "Company.slug ve Login Kapsamlama", Faz 7).
    slug: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    settings: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    users: Mapped[list["User"]] = relationship(back_populates="company")
