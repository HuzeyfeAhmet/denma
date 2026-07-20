from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base_model import TenantScopedBase

if TYPE_CHECKING:
    from src.models.user import User


class Role(TenantScopedBase):
    """Sistem geneli sablon roller (super_admin, firma_admini, operator,
    teslimatci) `company_id=NULL` ile tanimlanir (bkz. migration seed data,
    docs/data-model.md). Firma bazli ozel rol ihtiyaci dogarsa Faz 9'da
    (Firma Yonetimi) genisletilir — bkz. docs/phase-plan.md Faz 9 notu (AÇIK KARAR).
    """

    __tablename__ = "roles"
    __table_args__ = (
        UniqueConstraint("company_id", "name", name="uq_roles_company_id_name"),
    )

    # TenantMixin'in nullable=False kuralina KASITLI bir istisna: sistem geneli
    # sablon roller icin company_id NULL olabilir (bkz. docs/data-model.md).
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    # Ayri bir Permission tablosu yerine JSONB liste — bkz.
    # docs/architecture-decisions.md "Permission Modeli - JSONB mi, Iliskisel mi?"
    permissions: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )

    users: Mapped[list["User"]] = relationship(back_populates="role")
