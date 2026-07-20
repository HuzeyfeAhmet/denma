import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.models.user import User
from src.schemas.employee import EmployeeCreateRequest, EmployeeResponse, EmployeeUpdateRequest
from src.services import employee_service

# Tum /employees endpoint'leri require_permission("employee.manage") gerektirir
# (router seviyesinde uygulanir, tek tek endpoint'lere yazmaya gerek kalmaz).
router = APIRouter(
    prefix="/employees",
    tags=["employees"],
    dependencies=[Depends(require_permission("employee.manage"))],
)


@router.post("", response_model=EmployeeResponse, status_code=201)
async def create_employee(
    payload: EmployeeCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    return await employee_service.create_employee(db, current_user, payload)


@router.get("", response_model=list[EmployeeResponse])
async def list_employees(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[User]:
    return await employee_service.list_employees(db, current_user)


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(
    employee_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    return await employee_service.get_employee(db, current_user, employee_id)


@router.patch("/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: uuid.UUID,
    payload: EmployeeUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    return await employee_service.update_employee(db, current_user, employee_id, payload)
