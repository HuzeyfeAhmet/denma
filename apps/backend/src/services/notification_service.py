"""İç bildirim servisi (Faz 22).

Hedefleme (XOR): bir bildirim ya tek bir kullanıcıya (`recipient_user_id`) ya da
tek bir role (`recipient_role`) gider — ikisi birden ya da hiçbiri OLAMAZ. Bu
hem DB CheckConstraint'i (atlanamaz son savunma) hem de burada servis-katmanı
validasyonu (net hata mesajı) ile korunur (bkz. models/notification.py).

Tek-rol hedefleme bilinçli bir tasarım kısıtıdır: `recipient_role` tek bir
string olduğundan bir bildirimle iki role birden hedef verilemez; iki role
gerekiyorsa iki ayrı kayıt oluşturulur (örn. acil sipariş → firma_admini +
operator). Çoklu-rol yayın gerçek kullanımda ihtiyaç olursa `recipient_roles`
(array) olarak genişletilebilir (bkz. docs/notification-system.md).

create_notification COMMIT ETMEZ — çağıranın (örn. order_service.create_order,
stock_service.record_stock_movement) transaction'ının parçasıdır; böylece
bildirim, kendisini tetikleyen işlemle ATOMİK olarak commit/rollback olur.
`publish_event` aynı çağrı içinde yapılır (Bölüm 5) — canlı WS teslimi içindir.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.events import publish_event
from src.core.exceptions import NotFoundError, ValidationError
from src.core.tenant import apply_tenant_scope
from src.models.notification import Notification
from src.models.user import User


def _current_role_name(current_user: User) -> str | None:
    return current_user.role.name if current_user.role else None


def _target_filter(current_user: User):
    """Bir bildirimin bu kullanıcıya ait olması: doğrudan ona (recipient_user_id)
    VEYA rolüne (recipient_role) hedeflenmişse. Rol-hedefli bildirimler o roldeki
    tüm kullanıcılara görünür (örn. tüm operatörler acil sipariş bildirimini görür)."""
    role_name = _current_role_name(current_user)
    return or_(
        Notification.recipient_user_id == current_user.id,
        Notification.recipient_role == role_name,
    )


async def create_notification(
    db: AsyncSession,
    *,
    company_id: uuid.UUID,
    notification_type: str,
    title: str,
    message: str,
    recipient_user_id: uuid.UUID | None = None,
    recipient_role: str | None = None,
    reference_type: str | None = None,
    reference_id: uuid.UUID | None = None,
) -> Notification:
    # XOR: tam olarak biri dolu olmalı (DB constraint'inin servis-katmanı ikizi).
    if (recipient_user_id is None) == (recipient_role is None):
        raise ValidationError(
            "Bildirim hedefi geçersiz: recipient_user_id ve recipient_role'den "
            "tam olarak biri dolu olmalı (ikisi birden ya da hiçbiri olamaz)."
        )

    notification = Notification(
        company_id=company_id,
        recipient_user_id=recipient_user_id,
        recipient_role=recipient_role,
        notification_type=notification_type,
        title=title,
        message=message,
        reference_type=reference_type,
        reference_id=reference_id,
    )
    db.add(notification)
    await db.flush()  # notification.id + created_at için

    # Canlı WS teslimi: bağlı istemcilere anlık iletim (Bölüm 5). Payload, WS
    # handler'ın hedefe (user/rol) göre filtreleyebilmesi için hedef alanlarını
    # da taşır. publish, DB commit'inden ÖNCE olur (Bölüm 5 "aynı transaction");
    # nadiren dış commit rollback olursa oluşan WS balonu geçici bir UI etkisidir
    # (kayıt REST'te görünmez), güvenlik/veri bütünlüğü etkisi yoktur.
    await publish_event(
        "notification_created",
        company_id,
        {
            "id": str(notification.id),
            "recipient_user_id": str(recipient_user_id) if recipient_user_id else None,
            "recipient_role": recipient_role,
            "notification_type": notification_type,
            "title": title,
            "message": message,
            "reference_type": reference_type,
            "reference_id": str(reference_id) if reference_id else None,
        },
    )
    return notification


async def get_notifications_for_user(
    db: AsyncSession,
    current_user: User,
    *,
    unread_only: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[Notification]:
    stmt = apply_tenant_scope(select(Notification), Notification, current_user).where(
        _target_filter(current_user)
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    stmt = stmt.order_by(Notification.created_at.desc()).limit(limit).offset(offset)
    return list((await db.execute(stmt)).scalars().all())


async def get_unread_count(db: AsyncSession, current_user: User) -> int:
    stmt = (
        apply_tenant_scope(select(func.count(Notification.id)), Notification, current_user)
        .where(_target_filter(current_user))
        .where(Notification.is_read.is_(False))
    )
    return int((await db.execute(stmt)).scalar_one())


async def mark_as_read(
    db: AsyncSession, notification_id: uuid.UUID, current_user: User
) -> Notification:
    """Yalnız kendi bildirimini okundu işaretleyebilir (Faz 19 rol-kapsamlı
    sahiplik felsefesi). Başkasının/başka firmanın bildirimi 404 (görünmez)."""
    stmt = (
        apply_tenant_scope(
            select(Notification).where(Notification.id == notification_id),
            Notification,
            current_user,
        )
        .where(_target_filter(current_user))
    )
    notification = (await db.execute(stmt)).scalar_one_or_none()
    if notification is None:
        raise NotFoundError("Bildirim bulunamadi.")

    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    return notification
