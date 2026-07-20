from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import UUID

import jwt
import structlog
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from src.core.config import get_settings

logger = structlog.get_logger(__name__)

# ADR "Sifre Hashleme - argon2id": bcrypt yerine argon2id kullanilir
# (GPU/ASIC saldirilarina karsi daha dirençli kabul edilir).
_password_hasher = PasswordHasher()


def hash_password(plain: str) -> str:
    return _password_hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _password_hasher.verify(hashed, plain)
    except VerifyMismatchError:
        # Normal "yanlis sifre" durumu — loglanmaz, sadece basarisiz sayilir.
        return False
    except (InvalidHashError, VerificationError) as exc:
        # Veritabanindaki hash bozuk/parse edilemiyor — bu normal bir yanlis
        # sifre denemesinden farklidir (veri bütünlüğü sorunu), bu yuzden
        # ayirt edilebilir sekilde loglanir. Guvenlik acisindan yine de
        # "basarisiz" (False) donulur — hatali kapanmaz (fail closed).
        logger.error("password_hash_verification_failed", error=str(exc))
        return False


class InvalidTokenError(Exception):
    """Token imzasi gecersiz, suresi dolmus veya beklenen tipte degil."""


def _encode(payload: dict[str, Any]) -> str:
    settings = get_settings()
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(*, user_id: UUID, company_id: UUID | None, role: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "company_id": str(company_id) if company_id is not None else None,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
    }
    return _encode(payload)


def create_refresh_token(*, user_id: UUID) -> str:
    # Bkz. docs/security-and-compliance.md: refresh token'lar stateless'tir,
    # veritabaninda saklanmaz/iptal edilemez (AÇIK KARAR, ileri is notu).
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_refresh_token_expire_days),
    }
    return _encode(payload)


def decode_token(token: str, *, expected_type: Literal["access", "refresh"]) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise InvalidTokenError(str(exc)) from exc

    if payload.get("type") != expected_type:
        raise InvalidTokenError(
            f"Beklenen token tipi '{expected_type}', alinan: {payload.get('type')!r}"
        )

    return payload
