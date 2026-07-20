from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.models.company import Company
from src.models.user import User
from src.schemas.company import CompanyResponse, CompanyUpdateRequest
from src.services import company_service

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("/me", response_model=CompanyResponse)
async def get_my_company(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Company:
    return await company_service.get_my_company(db, current_user)


@router.patch(
    "/me",
    response_model=CompanyResponse,
    dependencies=[Depends(require_permission("company.manage"))],
)
async def update_my_company(
    payload: CompanyUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Company:
    return await company_service.update_my_company(db, current_user, payload)
