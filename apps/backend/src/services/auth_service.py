from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.exceptions import BadRequestError, ConfigurationError, UnauthorizedError
from src.core.roles import RoleName
from src.core.security import (
    InvalidTokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from src.models.company import Company
from src.models.role import Role
from src.models.user import User
from src.schemas.auth import RegisterCompanyRequest, TokenResponse

_INVALID_CREDENTIALS_MESSAGE = "Gecersiz kimlik bilgileri."

_TR_TRANSLATION = str.maketrans(
    {
        "ç": "c", "Ç": "c",
        "ğ": "g", "Ğ": "g",
        "ı": "i", "İ": "i", "I": "i",
        "ö": "o", "Ö": "o",
        "ş": "s", "Ş": "s",
        "ü": "u", "Ü": "u",
    }
)


def slugify(text: str) -> str:
    text = text.translate(_TR_TRANSLATION).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "firma"


async def _generate_unique_slug(db: AsyncSession, company_name: str) -> str:
    base_slug = slugify(company_name)
    candidate = base_slug
    suffix = 2
    while True:
        result = await db.execute(select(Company).where(Company.slug == candidate))
        if result.scalar_one_or_none() is None:
            return candidate
        candidate = f"{base_slug}-{suffix}"
        suffix += 1


def _issue_tokens(user: User, *, role_name: str) -> TokenResponse:
    access_token = create_access_token(
        user_id=user.id, company_id=user.company_id, role=role_name
    )
    refresh_token = create_refresh_token(user_id=user.id)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


def _assert_company_is_active(user: User) -> None:
    """Company.is_active=False olan bir firmanin kullanicilari giris
    yapamaz/oturumu yenileyemez (review bulgusu). company_id NULL ise
    (super_admin) bu kontrol atlanir — super_admin herhangi bir firmaya
    bagli degildir."""
    if user.company_id is not None and (user.company is None or not user.company.is_active):
        raise UnauthorizedError(_INVALID_CREDENTIALS_MESSAGE)


async def register_company(db: AsyncSession, payload: RegisterCompanyRequest) -> TokenResponse:
    async with db.begin():
        slug = await _generate_unique_slug(db, payload.company_name)

        company = Company(name=payload.company_name, slug=slug, settings={})
        db.add(company)
        await db.flush()

        # Roller sistem geneli sablonlardir (company_id IS NULL, bkz. Faz 6 seed
        # data) — bu filtre olmadan ileride ayni isimde firma-bazli bir rol
        # eklenirse scalar_one_or_none() MultipleResultsFound ile patlardi.
        role_result = await db.execute(
            select(Role).where(Role.name == RoleName.FIRMA_ADMINI, Role.company_id.is_(None))
        )
        firma_admini_role = role_result.scalar_one_or_none()
        if firma_admini_role is None:
            raise ConfigurationError(
                "'firma_admini' rolu bulunamadi; Faz 6 seed data migration'i uygulanmis mi?"
            )

        user = User(
            company_id=company.id,
            email=payload.admin_email,
            hashed_password=hash_password(payload.admin_password),
            full_name=payload.admin_full_name,
            role_id=firma_admini_role.id,
        )
        db.add(user)
        await db.flush()

    # user.role iliskisi burada bilerek atanmaz/lazy-load edilmez (async ORM'de
    # commit sonrasi senkron lazy-load MissingGreenlet hatasi verir); rol adi
    # zaten elimizdeki firma_admini_role'den doğrudan kullanilir.
    return _issue_tokens(user, role_name=firma_admini_role.name)


async def login(
    db: AsyncSession, *, company_slug: str | None, email: str, password: str
) -> TokenResponse:
    stmt = select(User).options(selectinload(User.role), selectinload(User.company))

    if company_slug is None:
        # ADR-015'in servis katmani karsiligi: Super Admin kapsami, company_id IS NULL.
        stmt = stmt.where(User.company_id.is_(None), User.email == email)
    else:
        company_result = await db.execute(select(Company).where(Company.slug == company_slug))
        company = company_result.scalar_one_or_none()
        if company is None:
            # Firma var mi yok mu bilgisini sizdirmamak icin genel hata donulur.
            raise UnauthorizedError(_INVALID_CREDENTIALS_MESSAGE)
        stmt = stmt.where(User.company_id == company.id, User.email == email)

    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    # "kullanici yok" ile "sifre yanlis" ayni mesajla doner (user enumeration onlemi).
    if user is None or not user.is_active or not verify_password(password, user.hashed_password):
        raise UnauthorizedError(_INVALID_CREDENTIALS_MESSAGE)

    # Firma pasiflestirilmisse (Company.is_active=False) calisanlari giris yapamaz.
    _assert_company_is_active(user)

    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()

    return _issue_tokens(user, role_name=user.role.name)


async def refresh_tokens(db: AsyncSession, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except InvalidTokenError as exc:
        raise UnauthorizedError("Gecersiz veya suresi dolmus refresh token.") from exc

    user_id = uuid.UUID(payload["sub"])
    result = await db.execute(
        select(User)
        .options(selectinload(User.role), selectinload(User.company))
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise UnauthorizedError("Kullanici bulunamadi veya aktif degil.")

    _assert_company_is_active(user)

    # Rotating refresh token: yeni access + yeni refresh donulur; eski refresh
    # token stateless mimari geregi (bkz. core/security.py) yine de gecerli kalir.
    return _issue_tokens(user, role_name=user.role.name)


async def change_password(
    db: AsyncSession, current_user: User, *, current_password: str, new_password: str
) -> None:
    """Kullanicinin kendi sifresini degistirmesi. require_permission GEREKMEZ —
    herkes kendi sifresini degistirebilir (get_current_user yeterli). Mevcut
    sifre dogrulanir; yeni sifre Faz 7 politikasina tabidir (schema seviyesinde).

    NOT: Refresh token'lar stateless oldugu icin (ADR-019) sifre degisikligi
    mevcut oturumlari DUSURMEZ — token iptali/blacklist Faz 29'a ertelenmis bir
    is (bkz. docs/auth-flow.md 'Ertelenen Guvenlik Konulari')."""
    if not verify_password(current_password, current_user.hashed_password):
        raise BadRequestError("Mevcut sifre yanlis.")
    current_user.hashed_password = hash_password(new_password)
    await db.commit()
