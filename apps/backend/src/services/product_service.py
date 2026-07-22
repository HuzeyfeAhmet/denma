from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError
from src.core.tenant import apply_tenant_scope
from src.models.category import Category
from src.models.product import Product
from src.models.user import User
from src.schemas.product import ProductCreateRequest, ProductUpdateRequest

_DUPLICATE_NAME_MESSAGE = "Bu isimde bir urun zaten mevcut."


async def _validate_category_ownership(
    db: AsyncSession, current_user: User, category_id: uuid.UUID
) -> None:
    # category_id baska bir firmaya ait olabilir; tenant-scoped kontrol
    # olmadan bir urun, baska bir firmanin kategorisine baglanabilirdi.
    stmt = apply_tenant_scope(
        select(Category.id).where(Category.id == category_id), Category, current_user
    )
    result = await db.execute(stmt)
    if result.scalar_one_or_none() is None:
        raise NotFoundError("Kategori bulunamadi.")


async def create_product(
    db: AsyncSession, current_user: User, payload: ProductCreateRequest
) -> Product:
    if payload.category_id is not None:
        await _validate_category_ownership(db, current_user, payload.category_id)

    # stock_quantity BILEREK payload'dan okunmaz — her yeni urun 0 stokla
    # baslar (bkz. models/product.py modul yorumu, ProductCreateRequest).
    product = Product(
        company_id=current_user.company_id,
        name=payload.name,
        category_id=payload.category_id,
        sales_price=payload.sales_price,
        purchase_price=payload.purchase_price,
        min_stock_level=payload.min_stock_level,
    )
    db.add(product)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(_DUPLICATE_NAME_MESSAGE) from exc

    await db.refresh(product)
    return product


async def list_products(
    db: AsyncSession,
    current_user: User,
    *,
    category_id: uuid.UUID | None = None,
    is_active: bool | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Product]:
    stmt = apply_tenant_scope(select(Product), Product, current_user)

    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if is_active is not None:
        stmt = stmt.where(Product.is_active == is_active)

    stmt = stmt.order_by(Product.name).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_product(db: AsyncSession, current_user: User, product_id: uuid.UUID) -> Product:
    stmt = apply_tenant_scope(
        select(Product).where(Product.id == product_id), Product, current_user
    )
    result = await db.execute(stmt)
    product = result.scalar_one_or_none()
    if product is None:
        raise NotFoundError("Urun bulunamadi.")
    return product


async def update_product(
    db: AsyncSession, current_user: User, product_id: uuid.UUID, payload: ProductUpdateRequest
) -> Product:
    # DIKKAT: bu fonksiyon stock_quantity'yi HICBIR SEKILDE okumaz/yazmaz —
    # ProductUpdateRequest'te bu alan zaten yok (bkz. schemas/product.py).
    # Stok miktarini degistirmenin tek yolu Faz 13'teki stock_service.py'dir.
    product = await get_product(db, current_user, product_id)

    if payload.category_id is not None:
        await _validate_category_ownership(db, current_user, payload.category_id)
        product.category_id = payload.category_id
    if payload.name is not None:
        product.name = payload.name
    if payload.sales_price is not None:
        product.sales_price = payload.sales_price
    if payload.purchase_price is not None:
        product.purchase_price = payload.purchase_price
    if payload.min_stock_level is not None:
        product.min_stock_level = payload.min_stock_level

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(_DUPLICATE_NAME_MESSAGE) from exc

    await db.refresh(product)
    return product


async def deactivate_product(db: AsyncSession, current_user: User, product_id: uuid.UUID) -> Product:
    # Hard delete yok (Faz 9 prensibi) — sadece is_active=False.
    product = await get_product(db, current_user, product_id)
    product.is_active = False
    await db.commit()
    await db.refresh(product)
    return product


async def list_low_stock_products(db: AsyncSession, current_user: User) -> list[Product]:
    stmt = apply_tenant_scope(
        select(Product).where(
            Product.is_active.is_(True), Product.stock_quantity <= Product.min_stock_level
        ),
        Product,
        current_user,
    ).order_by(Product.name)
    result = await db.execute(stmt)
    return list(result.scalars().all())
