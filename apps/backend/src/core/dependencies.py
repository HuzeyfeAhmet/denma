from __future__ import annotations

import uuid

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import UnauthorizedError
from src.core.security import InvalidTokenError, decode_token
from src.models.user import User

# NOT: Bu dependency sadece kimlik dogrulama (authentication) yapar. Rol/izin
# kontrolu (authorization/RBAC) burada YOKTUR — Faz 8 (Tenant Izolasyon
# Katmani) bu dependency'nin uzerine rol/izin kontrolu ekleyecektir.
# Bkz. docs/auth-flow.md "Faz 8'e Not".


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
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise UnauthorizedError("Kullanici bulunamadi veya aktif degil.")

    return user
