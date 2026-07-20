from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.schemas.auth import LoginRequest, RefreshRequest, RegisterCompanyRequest, TokenResponse
from src.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register-company", response_model=TokenResponse, status_code=201)
async def register_company(
    payload: RegisterCompanyRequest, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    return await auth_service.register_company(db, payload)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    return await auth_service.login(
        db, company_slug=payload.company_slug, email=payload.email, password=payload.password
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    return await auth_service.refresh_tokens(db, payload.refresh_token)
