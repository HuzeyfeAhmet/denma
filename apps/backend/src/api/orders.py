import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_any_permission, require_permission
from src.models.order import OrderPriority, OrderStatus
from src.models.user import User
from src.schemas.order import (
    AssignDelivererRequest,
    DeliveryOrderResponse,
    OrderCreateRequest,
    OrderPriorityUpdateRequest,
    OrderResponse,
    OrderStatusUpdateRequest,
    OrderUpdateRequest,
)
from src.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=201,
    dependencies=[Depends(require_permission("order.create"))],
)
async def create_order(
    payload: OrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.create_order(
        db,
        current_user,
        customer_id=payload.customer_id,
        items=payload.items,
        priority=payload.priority,
        note=payload.note,
        delivery_address=payload.delivery_address,
    )


@router.get(
    "",
    response_model=list[OrderResponse],
    dependencies=[Depends(require_permission("order.read"))],
)
async def list_orders(
    status: OrderStatus | None = Query(default=None),
    customer_id: uuid.UUID | None = Query(default=None),
    priority: OrderPriority | None = Query(default=None),
    created_from: datetime | None = Query(default=None),
    created_to: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.list_orders(
        db,
        current_user,
        status=status,
        customer_id=customer_id,
        priority=priority,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )


# NOT: /my-deliveries, /{order_id}'DEN ONCE tanimlanmalidir — aksi halde FastAPI
# "my-deliveries" string'ini bir order_id (UUID) olarak eslestirmeye calisir
# (ayni desen: api/customers.py /search, api/products.py /low-stock).
@router.get(
    "/my-deliveries",
    response_model=list[DeliveryOrderResponse],
    dependencies=[Depends(require_permission("delivery.view_own"))],
)
async def my_deliveries(
    include_delivered_today: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.list_my_deliveries(
        db,
        current_user,
        include_delivered_today=include_delivered_today,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    dependencies=[Depends(require_permission("order.read"))],
)
async def get_order(
    order_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.get_order(db, current_user, order_id)


@router.patch(
    "/{order_id}",
    response_model=OrderResponse,
    dependencies=[Depends(require_permission("order.manage"))],
)
async def update_order(
    order_id: uuid.UUID,
    payload: OrderUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.update_order(db, current_user, order_id, payload)


@router.patch(
    "/{order_id}/assign-deliverer",
    response_model=OrderResponse,
    dependencies=[Depends(require_permission("order.manage"))],
)
async def assign_deliverer(
    order_id: uuid.UUID,
    payload: AssignDelivererRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.assign_deliverer(db, current_user, order_id, payload.deliverer_id)


@router.patch(
    "/{order_id}/priority",
    response_model=OrderResponse,
    # Sadece order.manage (firma_admini/operator/super_admin). Teslimatçı bir
    # siparişi acil/normal yapamaz (Faz 21 test: test_order_priority_permissions).
    dependencies=[Depends(require_permission("order.manage"))],
)
async def change_order_priority(
    order_id: uuid.UUID,
    payload: OrderPriorityUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.change_priority(db, current_user, order_id, payload.priority)


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    # Kaba filtre: order.manage (firma_admini/operator) VEYA delivery.mark_delivered
    # (teslimatci). ASIL ince-taneli kisit (sahiplik + OUT_FOR_DELIVERY→DELIVERED)
    # order_service.update_order_status içinde uygulanır (Faz 19 Bölüm 5).
    dependencies=[Depends(require_any_permission("order.manage", "delivery.mark_delivered"))],
)
async def update_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await order_service.update_order_status(db, current_user, order_id, payload.status)
