from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError
from src.core.tenant import apply_tenant_scope
from src.models.category import Category
from src.models.user import User
from src.schemas.category import CategoryCreateRequest, CategoryUpdateRequest

_DUPLICATE_NAME_MESSAGE = "Bu isimde bir kategori zaten mevcut."


async def create_category(
    db: AsyncSession, current_user: User, payload: CategoryCreateRequest
) -> Category:
    category = Category(company_id=current_user.company_id, name=payload.name)
    db.add(category)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(_DUPLICATE_NAME_MESSAGE) from exc
    await db.refresh(category)
    return category


async def list_categories(db: AsyncSession, current_user: User) -> list[Category]:
    stmt = apply_tenant_scope(select(Category), Category, current_user).order_by(Category.name)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_category(db: AsyncSession, current_user: User, category_id: uuid.UUID) -> Category:
    stmt = apply_tenant_scope(
        select(Category).where(Category.id == category_id), Category, current_user
    )
    result = await db.execute(stmt)
    category = result.scalar_one_or_none()
    if category is None:
        raise NotFoundError("Kategori bulunamadi.")
    return category


async def update_category(
    db: AsyncSession, current_user: User, category_id: uuid.UUID, payload: CategoryUpdateRequest
) -> Category:
    category = await get_category(db, current_user, category_id)

    if payload.name is not None:
        category.name = payload.name
    if payload.is_active is not None:
        category.is_active = payload.is_active

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(_DUPLICATE_NAME_MESSAGE) from exc
    await db.refresh(category)
    return category
