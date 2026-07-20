from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import BadRequestError, NotFoundError
from src.models.company import Company
from src.models.user import User
from src.schemas.company import CompanyUpdateRequest


async def get_my_company(db: AsyncSession, current_user: User) -> Company:
    if current_user.company_id is None:
        # Super admin herhangi bir firmaya bagli degildir (ADR-015); bu yuzden
        # "kendi firmasi" kavraminin bir karsiligi yoktur. Acikca kodlanmis hata.
        raise BadRequestError("Super admin'in kendi bir firmasi yoktur.")

    company = await db.get(Company, current_user.company_id)
    if company is None:
        raise NotFoundError("Firma bulunamadi.")
    return company


async def update_my_company(
    db: AsyncSession, current_user: User, payload: CompanyUpdateRequest
) -> Company:
    company = await get_my_company(db, current_user)

    if payload.name is not None:
        company.name = payload.name

    if payload.settings is not None:
        # Sadece ust seviye (top-level) anahtarlar birlestirilir (working_hours,
        # ai_settings, contact_info); ic ice derin birlestirme yapilmaz — bu
        # fazin kapsami icin yeterlidir (bkz. docs/company-management.md).
        current_settings = dict(company.settings or {})
        current_settings.update(payload.settings.model_dump(exclude_unset=True))
        company.settings = current_settings

    await db.commit()
    await db.refresh(company)
    return company
