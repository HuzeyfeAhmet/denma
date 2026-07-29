import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.models.user import User
from src.schemas.notification import NotificationResponse, UnreadCountResponse
from src.services import notification_service

# NOT: Bildirim endpoint'leri require_permission KULLANMAZ — herkes (her rol)
# YALNIZ kendi bildirimlerini görür/işaretler. Kapsam, servis katmanındaki
# hedef filtresiyle (recipient_user_id == ben VEYA recipient_role == rolüm) ve
# apply_tenant_scope ile sağlanır; ayrı bir izin gereksizdir.
router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await notification_service.get_notifications_for_user(
        db, current_user, unread_only=unread_only, limit=limit, offset=offset
    )


# /unread-count, /{id}/read'den önce tanımlı (statik path; UUID ile çakışmaz ama
# okunabilirlik için REST kaynaklarının başında).
@router.get("/unread-count", response_model=UnreadCountResponse)
async def unread_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    count = await notification_service.get_unread_count(db, current_user)
    return UnreadCountResponse(count=count)


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await notification_service.mark_as_read(db, notification_id, current_user)
