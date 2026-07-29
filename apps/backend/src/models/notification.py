from __future__ import annotations

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import TenantScopedBase


class Notification(TenantScopedBase):
    """İç bildirim (Faz 22). Bir kullanıcıya (`recipient_user_id`) VEYA bir role
    (`recipient_role`) hedeflenir — ikisi birden değil, hiçbiri değil (XOR).

    XOR neden hem CheckConstraint hem servis validasyonu ile korunuyor: servis
    katmanı kullanıcıya net bir hata mesajı verir (erken, okunabilir); veritabanı
    CheckConstraint'i ise ATLANAMAZ son savunmadır — ileride başka bir kod yolu
    (örn. toplu içe aktarma, bir migration script'i) servis katmanını atlarsa bile
    tutarsız bir kayıt (iki hedef ya da hedefsiz) veritabanına asla giremez
    (bkz. docs/notification-system.md, FinanceEntry'deki aynı "generic reference"
    ve check-constraint felsefesi).

    `reference_type`/`reference_id`: Faz 13/17'deki generic referans deseninin
    devamı (örn. reference_type="order", reference_id=<order.id>) — bildirime
    tıklanınca ilgili kayda gidilebilsin diye.
    """

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "(recipient_user_id IS NULL) <> (recipient_role IS NULL)",
            name="ck_notifications_recipient_xor",
        ),
        # Okunmamış sayaç ve liste sorguları hedef+firma bazlıdır.
        Index("ix_notifications_recipient_user", "company_id", "recipient_user_id"),
        Index("ix_notifications_recipient_role", "company_id", "recipient_role"),
    )

    recipient_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    recipient_role: Mapped[str | None] = mapped_column(String, nullable=True)
    notification_type: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    message: Mapped[str] = mapped_column(String, nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String, nullable=True)
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
