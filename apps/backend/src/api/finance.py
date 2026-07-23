from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.models.user import User
from src.schemas.finance import (
    CashBalanceResponse,
    FinanceEntryCreateRequest,
    FinanceEntryResponse,
    FinanceSummaryResponse,
)
from src.services import finance_service

# Finans modulu SADECE firma_admini'ye acilir (operator'e finance.* verilmez —
# bkz. migration c1d2e3f4a5b6, tests/test_finance_permissions.py).
router = APIRouter(prefix="/finance", tags=["finance"])


@router.post(
    "/entries",
    response_model=FinanceEntryResponse,
    status_code=201,
    dependencies=[Depends(require_permission("finance.manage"))],
)
async def create_entry(
    payload: FinanceEntryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await finance_service.create_manual_entry(
        db,
        current_user,
        entry_type=payload.entry_type,
        category=payload.category,
        amount=payload.amount,
        entry_date=payload.entry_date,
        description=payload.description,
    )


@router.get(
    "/entries",
    response_model=list[FinanceEntryResponse],
    dependencies=[Depends(require_permission("finance.view"))],
)
async def list_entries(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    entry_type: str | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await finance_service.list_entries(
        db,
        current_user,
        date_from=date_from,
        date_to=date_to,
        entry_type=entry_type,
        category=category,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/summary",
    response_model=FinanceSummaryResponse,
    dependencies=[Depends(require_permission("finance.view"))],
)
async def get_summary(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await finance_service.get_finance_summary(
        db, current_user, date_from=date_from, date_to=date_to
    )


@router.get(
    "/cash-balance",
    response_model=CashBalanceResponse,
    dependencies=[Depends(require_permission("finance.view"))],
)
async def get_cash_balance(
    as_of_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await finance_service.get_cash_balance(db, current_user, as_of_date=as_of_date)
