from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, inspect
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base_model import TenantScopedBase

if TYPE_CHECKING:
    from src.models.company import Company
    from src.models.role import Role


class User(TenantScopedBase):
    """Bkz. docs/architecture-decisions.md "User.company_id Istisnasi":
    company_id bu modelde TenantMixin'in genel kuralinin aksine nullable'dir;
    sadece role.name == "super_admin" olan kullanicilarda bos birakilabilir.
    Diger tum roller icin bu, veritabani constraint'i DEGILDIR — sadece
    olusturma akislarinin (auth_service.register_company,
    employee_service.create_employee) her zaman current_user.company_id
    kullanmasiyla yapisal olarak saglanir; ayrik bir dogrulama adimi yoktur
    (bkz. docs/security-and-compliance.md).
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
    # Hash'leme core/security.py::hash_password() ile argon2id kullanir (ADR-018).
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    # auth_service.login() basarili girişte doldurur.
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    company: Mapped["Company | None"] = relationship(back_populates="users")
    role: Mapped["Role"] = relationship(back_populates="users")

    @property
    def role_name(self) -> str:
        """Response semalarinin (EmployeeResponse) kolayca okuyabilmesi icin.

        `role_id` NOT NULL oldugu icin `role` iliskisi hicbir zaman None
        olamaz; asil risk iliskinin ONCEDEN (selectinload ile) yuklenmemis
        olmasidir — bu durumda SQLAlchemy'nin async ORM'i sessizce None
        DONMEZ, `MissingGreenlet` ile patlar. Bu property, o hatayi
        kaynaginda daha anlasilir bir mesajla yakalar."""
        if "role" in inspect(self).unloaded:
            raise RuntimeError(
                "User.role onceden yuklenmemis (selectinload(User.role) kullanin) — "
                "role_name'e erisilemez."
            )
        return self.role.name
