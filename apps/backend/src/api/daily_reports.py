from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.core.exceptions import NotFoundError
from src.models.user import User
from src.schemas.daily_report import DailyReportResponse
from src.services import daily_report_service

# Gün sonu raporu finans verisi içerir; Faz 17 finans kısıtıyla tutarlı olarak
# yalnız firma_admini erişir (operator'e report.* verilmez).
router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "/daily",
    response_model=DailyReportResponse,
    dependencies=[Depends(require_permission("report.manage"))],
)
async def generate_daily_report(
    date_param: date | None = Query(default=None, alias="date"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # "date" verilmezse bugün (UTC gün sınırı, finans/dashboard ile tutarlı).
    from datetime import datetime, timezone

    report_date = date_param or datetime.now(timezone.utc).date()
    return await daily_report_service.generate_daily_report(db, current_user, report_date)


@router.get(
    "/daily",
    response_model=list[DailyReportResponse],
    dependencies=[Depends(require_permission("report.view"))],
)
async def list_daily_reports(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await daily_report_service.list_daily_reports(
        db, current_user, date_from=date_from, date_to=date_to, limit=limit, offset=offset
    )


@router.get(
    "/daily/{report_date}",
    response_model=DailyReportResponse,
    dependencies=[Depends(require_permission("report.view"))],
)
async def get_daily_report(
    report_date: date,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Otomatik OLUŞTURMAZ — "tek tuşla" kapatma bilinçli bir eylemdir. Rapor
    # yoksa 404 (sessizce arka planda oluşturulmaz).
    report = await daily_report_service.get_daily_report(db, current_user, report_date)
    if report is None:
        raise NotFoundError("Bu tarih icin gun sonu raporu henuz olusturulmamis.")
    return report
