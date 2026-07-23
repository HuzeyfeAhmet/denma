# Bu iki endpoint kanit amaclidir (Faz 8) — gercek bir CRUD modulu degildir.
# Faz 9'dan itibaren genisletilecektir. Amac: apply_tenant_scope +
# require_permission'in gercekten calistigini kanitlamak (bkz.
# docs/multi-tenant-architecture.md, tests/test_tenant_isolation.py).
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_permission
from src.core.tenant import apply_tenant_scope
from src.models.user import User
from src.schemas.user import UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> User:
    # UserResponse.role, get_current_user'in selectinload ettigi `role`
    # iliskisinden field_validator ile ad'a indirgenir (bkz. schemas/user.py).
    return current_user


@router.get(
    "",
    response_model=list[UserResponse],
    dependencies=[Depends(require_permission("employee.manage"))],
)
async def list_users(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[User]:
    # DOGRU kullanim: apply_tenant_scope. YANLIS olan, elle
    # select(User).where(User.company_id == current_user.company_id) yazmaktir
    # (bkz. docs/multi-tenant-architecture.md). `role`, UserResponse.role için
    # eager-load edilir (aksi halde async lazy-load hatasi olurdu).
    stmt = apply_tenant_scope(select(User).options(selectinload(User.role)), User, current_user)
    result = await db.execute(stmt)
    return list(result.scalars().all())
