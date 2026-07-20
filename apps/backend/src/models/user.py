from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base_model import Base, TenantMixin

if TYPE_CHECKING:
    from src.models.company import Company
    from src.models.role import Role


class User(Base, TenantMixin):
    """Bkz. docs/architecture-decisions.md "User.company_id Istisnasi":
    company_id bu modelde TenantMixin'in genel kuralinin aksine nullable'dir;
    sadece role.name == "super_admin" olan kullanicilarda bos birakilabilir.
    Diger tum roller icin bu, veritabani constraint'i degil, Faz 7'de servis
    katmaninda dogrulanacaktir — bkz. docs/security-and-compliance.md.
    """

    __tablename__ = "users"
    __table_args__ = (
        # Farkli firmalarda ayni email'li kullanici olabilir, tek firma icinde olamaz.
        UniqueConstraint("company_id", "email", name="uq_users_company_id_email"),
    )

    # TenantMixin'in nullable=False kuralina KASITLI bir istisna: Super Admin
    # kullanicilarinda company_id bos olabilir (bkz. ADR "User.company_id Istisnasi").
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True, index=True
    )

    email: Mapped[str] = mapped_column(String, nullable=False)
    # Sadece kolon; hash'leme mantigi (bcrypt/argon2) Faz 7'nin kapsamina girer.
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    # Faz 7'de doldurulacak.
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    company: Mapped["Company | None"] = relationship(back_populates="users")
    role: Mapped["Role"] = relationship(back_populates="users")

    @property
    def role_name(self) -> str | None:
        """Response semalarinin (EmployeeResponse) kolayca okuyabilmesi icin.
        `role` iliskisinin onceden (selectinload ile) yuklenmis olmasi gerekir."""
        return self.role.name if self.role is not None else None
