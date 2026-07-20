import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.models.user import User
from src.schemas.customer import CustomerCreateRequest, CustomerResponse, CustomerUpdateRequest
from src.services import customer_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post(
    "",
    response_model=CustomerResponse,
    status_code=201,
    dependencies=[Depends(require_permission("customer.create"))],
)
async def create_customer(
    payload: CustomerCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.create_customer(db, current_user, payload)


@router.get(
    "",
    response_model=list[CustomerResponse],
    dependencies=[Depends(require_permission("customer.read"))],
)
async def list_customers(
    name: str | None = Query(default=None),
    phone: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.list_customers(
        db, current_user, name=name, phone=phone, limit=limit, offset=offset
    )


# NOT: /search, /{customer_id}'DEN ONCE tanimlanmalidir — aksi halde FastAPI
# "search" string'ini bir customer_id (UUID) olarak eslestirmeye calisir ve
# 422 doner. Route sirasi kayitli oldugu sira ile eslesir.
@router.get(
    "/search",
    response_model=CustomerResponse,
    dependencies=[Depends(require_permission("customer.read"))],
)
async def search_customer(
    phone: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.search_customer_by_phone(db, current_user, phone)


@router.get(
    "/{customer_id}",
    response_model=CustomerResponse,
    dependencies=[Depends(require_permission("customer.read"))],
)
async def get_customer(
    customer_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.get_customer(db, current_user, customer_id)


@router.patch(
    "/{customer_id}",
    response_model=CustomerResponse,
    dependencies=[Depends(require_permission("customer.manage"))],
)
async def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.update_customer(db, current_user, customer_id, payload)


@router.patch(
    "/{customer_id}/deactivate",
    response_model=CustomerResponse,
    dependencies=[Depends(require_permission("customer.manage"))],
)
async def deactivate_customer(
    customer_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.deactivate_customer(db, current_user, customer_id)
