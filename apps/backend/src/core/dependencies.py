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

    user_id = uuid.UUID(payload["sub"])
    result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise UnauthorizedError("Kullanici bulunamadi veya aktif degil.")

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

        if current_user.role.name == "super_admin":
            return current_user

        if permission in (current_user.role.permissions or []):
            return current_user

        raise ForbiddenError(f"Bu islem icin '{permission}' izni gerekiyor.")

    return _check
