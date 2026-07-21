from __future__ import annotations

import uuid
from enum import StrEnum

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class SubscriberAction(StrEnum):
    ASSIGNED = "assigned"
    REASSIGNED = "reassigned"
    REMOVED = "removed"


class SubscriberNumberHistory(TenantScopedBase):
    """Abone numarasi atama/devretme/kaldirma denetim izi (audit trail).

    Neden ayri bir tablo (Customer uzerinde bir alan degil): bir abone numarasi
    zaman icinde bir musteriden alinip baska bir musteriye atanabilir (orn.
    eski abone tasinir, yeni sakin ayni numarayi devralir) — bu gecisin ne
    zaman, kimden kime, kim tarafindan yapildiginin KALICI kaydi gerekir
    (bkz. docs/subscriber-system.md).

    Kayitlar degismezdir (immutable): TenantScopedBase'den gelen `updated_at`
    alani bu tabloda anlamsizdir ve KULLANILMAZ — ortak taban sinifin
    tutarliligi (CI reflection testi, apply_tenant_scope'un ModelT bound'u)
    ayri hafif bir taban tanimlamaktan daha degerli bulundu.
    """

    __tablename__ = "subscriber_number_history"

    subscriber_number: Mapped[str] = mapped_column(String, nullable=False)
    # Numaranin bu kayit ANINDAKI sahibi; kaldirilip kimseye atanmamissa NULL.
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String, nullable=False)
    # reassigned/removed durumunda onceki sahip.
    previous_customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), nullable=True
    )
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    note: Mapped[str | None] = mapped_column(String, nullable=True)
