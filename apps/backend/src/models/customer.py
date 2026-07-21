from __future__ import annotations

from sqlalchemy import Boolean, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class Customer(TenantScopedBase):
    """Musteri karti (CRM). Hem yonetim panelinden hem ileride (Faz 23+) AI
    telefon sisteminden kullanilir — `phone` alani normalize_phone_number()
    ile normalize edilmis halde saklanir (bkz. core/phone_utils.py,
    docs/customer-management.md)."""

    __tablename__ = "customers"
    __table_args__ = (
        UniqueConstraint("company_id", "phone", name="uq_customers_company_id_phone"),
        # NULL degerler bu kisita TABI DEGILDIR — PostgreSQL'de birden fazla NULL
        # unique constraint'i ihlal etmez; abone numarasi opsiyonel oldugu icin
        # bu bilinclidir (bkz. docs/subscriber-system.md, Faz 11).
        UniqueConstraint(
            "company_id", "subscriber_number", name="uq_customers_company_id_subscriber_number"
        ),
    )

    full_name: Mapped[str] = mapped_column(String, nullable=False)
    # Normalize edilmis halde saklanir (+90XXXXXXXXXX). (company_id, phone)
    # unique constraint'inin alttaki index'i GET /customers/search'un dayandigi
    # sorgu seklini (company_id + phone esitligi) zaten kapsar — ayrica tekil
    # bir index'e gerek yoktur.
    phone: Mapped[str] = mapped_column(String, nullable=False)
    # Opsiyonel abone numarasi (Faz 11). Aramalar (company_id, subscriber_number)
    # bilesik unique constraint'inin index'ine dayanir — phone'daki gerekceyle
    # ayni sekilde ayrica tekil bir index'e gerek yoktur.
    subscriber_number: Mapped[str | None] = mapped_column(String, nullable=True)
    address: Mapped[str | None] = mapped_column(String, nullable=True)
    neighborhood: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
