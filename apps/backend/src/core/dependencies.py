from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.database import get_db
from src.core.exceptions import ForbiddenError, UnauthorizedError
from src.core.roles import RoleName
from src.core.security import InvalidTokenError, decode_token
from src.models.user import User

# NOT: get_current_user() sadece kimlik dogrulama (authentication) yapar —
# gecerli bir token'i cozup ilgili User'i doner. Rol/izin kontrolu
# (authorization/RBAC) require_permission() ile ayri bir katmanda uygulanir
# (Faz 8). Bkz. docs/multi-tenant-architecture.md.


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Kimlik dogrulama bilgisi eksik.")

    token = authorization.split(" ", 1)[1]

    try:
        payload = decode_token(token, expected_type="access")
    except InvalidTokenError as exc:
        raise UnauthorizedError("Gecersiz veya suresi dolmus token.") from exc

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError, TypeError) as exc:
        # Imzasi/suresi gecerli ama 'sub' alani eksik/bozuk bir token — bu bir
        # sunucu hatasi degil, gecersiz kimlik dogrulama bilgisidir (401).
        raise UnauthorizedError("Gecersiz token icerigi.") from exc

    result = await db.execute(
        select(User)
        .options(selectinload(User.role), selectinload(User.company))
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise UnauthorizedError("Kullanici bulunamadi veya aktif degil.")

    # Firma pasiflestirilmisse (Company.is_active=False), o firmanin
    # kullanicilari mevcut access token'lariyla bile islem yapamaz (review
    # bulgusu). company_id NULL ise (super_admin) bu kontrol atlanir.
    if user.company_id is not None and (user.company is None or not user.company.is_active):
        raise UnauthorizedError("Firma pasif durumda.")

    return user


def require_permission(permission: str) -> Callable[..., Coroutine[Any, Any, User]]:
    """Verilen izne (`permission`) sahip kullanicilari gecirir, digerlerini
    403 ile reddeder. `permission` string'leri docs/data-model.md'deki Faz 6
    seed data formatiyla tutarlidir (orn. "order.manage", "employee.manage").

    `super_admin` rolu, permission listesinde olmasa bile HER ZAMAN gecer —
    bu istisna acikca kodlanmistir, ortuk birakilmamistir.
    """

    async def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role is None:
            raise ForbiddenError("Kullanicinin bir rolu tanimli degil.")

        if current_user.role.name == RoleName.SUPER_ADMIN:
            return current_user

        if permission in (current_user.role.permissions or []):
            return current_user

        raise ForbiddenError(f"Bu islem icin '{permission}' izni gerekiyor.")

    return _check


def require_any_permission(*permissions: str) -> Callable[..., Coroutine[Any, Any, User]]:
    """Verilen izinlerden EN AZ BIRINE sahip kullanicilari gecirir. Bir
    endpoint'e birden fazla rolun (farkli izinlerle) girebildigi ama asil
    ince-taneli kisitin servis katmaninda uygulandigi durumlar icin (Faz 19:
    PATCH /orders/{id}/status hem order.manage hem delivery.mark_delivered
    sahiplerine acik; teslimatci-ozel sahiplik/durum kisiti
    order_service.update_order_status icinde — bkz. docs/delivery-system.md).

    `super_admin` her zaman gecer (require_permission ile ayni istisna)."""

    async def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role is None:
            raise ForbiddenError("Kullanicinin bir rolu tanimli degil.")

        if current_user.role.name == RoleName.SUPER_ADMIN:
            return current_user

        user_permissions = current_user.role.permissions or []
        if any(permission in user_permissions for permission in permissions):
            return current_user

        raise ForbiddenError(
            f"Bu islem icin su izinlerden biri gerekiyor: {', '.join(permissions)}."
        )

    return _check
