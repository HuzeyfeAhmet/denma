from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.models.user import User
from src.schemas.dashboard import DashboardSummary
from src.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummary,
    dependencies=[Depends(require_permission("order.read"))],
)
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # order.read: hem firma_admini hem operator. Dashboard verisi cogunlukla
    # operasyoneldir (siparis/stok). Ciro rakaminin ayri bir izinle
    # (orn. finance.view) kisitlanip kisitlanmayacagi AÇIK KARAR — bkz.
    # docs/dashboard.md / ADR-033.
    return await dashboard_service.get_summary(db, current_user)
