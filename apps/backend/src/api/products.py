import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.models.user import User
from src.schemas.product import ProductCreateRequest, ProductResponse, ProductUpdateRequest
from src.schemas.stock_movement import StockMovementCreateRequest, StockMovementResponse
from src.services import product_service, stock_service

router = APIRouter(prefix="/products", tags=["products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=201,
    dependencies=[Depends(require_permission("product.manage"))],
)
async def create_product(
    payload: ProductCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await product_service.create_product(db, current_user, payload)


@router.get(
    "",
    response_model=list[ProductResponse],
    dependencies=[Depends(require_permission("product.read"))],
)
async def list_products(
    category_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await product_service.list_products(
        db, current_user, category_id=category_id, is_active=is_active, limit=limit, offset=offset
    )


# NOT: /low-stock, /{product_id}'DEN ONCE tanimlanmalidir — aksi halde
# FastAPI "low-stock" string'ini bir product_id (UUID) olarak eslestirmeye
# calisir ve 422 doner (bkz. api/customers.py'deki ayni desen, /search).
@router.get(
    "/low-stock",
    response_model=list[ProductResponse],
    dependencies=[Depends(require_permission("product.read"))],
)
async def list_low_stock_products(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await product_service.list_low_stock_products(db, current_user)


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("product.read"))],
)
async def get_product(
    product_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await product_service.get_product(db, current_user, product_id)


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("product.manage"))],
)
async def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await product_service.update_product(db, current_user, product_id, payload)


@router.patch(
    "/{product_id}/deactivate",
    response_model=ProductResponse,
    dependencies=[Depends(require_permission("product.manage"))],
)
async def deactivate_product(
    product_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await product_service.deactivate_product(db, current_user, product_id)


@router.post(
    "/{product_id}/stock-movements",
    response_model=StockMovementResponse,
    status_code=201,
    dependencies=[Depends(require_permission("stock.manage"))],
)
async def create_stock_movement(
    product_id: uuid.UUID,
    payload: StockMovementCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # reference_type/reference_id BILEREK burada gecirilmiyor — dis API'den
    # her zaman "manual" olarak kaydedilir (bkz. schemas/stock_movement.py).
    return await stock_service.record_stock_movement(
        db,
        product_id,
        payload.movement_type,
        payload.quantity,
        current_user,
        reference_type="manual",
        note=payload.note,
    )


@router.get(
    "/{product_id}/stock-movements",
    response_model=list[StockMovementResponse],
    dependencies=[Depends(require_permission("stock.read"))],
)
async def list_stock_movements(
    product_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await stock_service.list_stock_movements(
        db, current_user, product_id, limit=limit, offset=offset
    )
