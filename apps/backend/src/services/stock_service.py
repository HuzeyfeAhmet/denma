from __future__ import annotations

import uuid
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError
from src.core.roles import RoleName
from src.core.tenant import apply_tenant_scope
from src.models.product import Product
from src.models.stock_movement import StockMovement
from src.models.user import User
from src.services import notification_service

_INSUFFICIENT_STOCK_MESSAGE = "Yetersiz stok: mevcut stoktan fazla cikis yapilamaz."


async def apply_stock_movement(
    db: AsyncSession,
    product_id: uuid.UUID,
    movement_type: Literal["in", "out"],
    quantity: int,
    current_user: User,
    *,
    reference_type: str | None = None,
    reference_id: uuid.UUID | None = None,
    note: str | None = None,
) -> tuple[Product, StockMovement]:
    """Stok hareketini uygular ama COMMIT ETMEZ — cagiran, daha genis bir
    transaction'in parcasi olarak kullanir (orn. order_service.create_order
    tek transaction'da birden fazla kalemi dusuruyor; her kalemde commit
    edilseydi, sonraki bir kalemin yetersiz stogu ilk kalemlerin dusumunu
    geri alamaz, kismi bir siparis olusurdu — bu KESINLIKLE olmamali).

    Urun satiri `SELECT ... FOR UPDATE` ile kilitlenerek okunur — bu ATLANAMAZ
    bir gereksinimdir. Gerekce: iki eszamanli istek (orn. iki farkli siparis
    ayni anda ayni urunun son 1 adedini dusurmeye calisirsa) kilit olmadan
    ikisi de ayni `stock_quantity`'yi okuyup dusurebilir, sonuc tutarsiz
    (hatta negatif) bir deger olurdu. `FOR UPDATE`, ikinci istegin birincinin
    transaction'i commit/rollback olana kadar bu satirda BEKLEMESINI saglar
    (bkz. docs/stock-management.md, tests/test_stock_concurrency.py).

    Yetersiz stok durumundaki `ConflictError` mesajina urun adi ve mevcut
    miktar eklenir — cagiran (orn. siparis akisi) hangi urunun/ne kadar
    yetersiz oldugunu kullaniciya/AI'a net bildirebilsin diye.
    """
    stmt = apply_tenant_scope(
        select(Product).where(Product.id == product_id), Product, current_user
    ).with_for_update()
    product = (await db.execute(stmt)).scalar_one_or_none()
    if product is None:
        raise NotFoundError("Urun bulunamadi.")

    previous_quantity = product.stock_quantity

    if movement_type == "out":
        if previous_quantity - quantity < 0:
            # Negatif stok/backorder desteklenmez (ADR-028, bkz.
            # docs/architecture-decisions.md) — bir su/tup bayii fiziksel
            # stoğu olmayan bir urunu teslim edemez.
            raise ConflictError(
                f"Yetersiz stok: '{product.name}' urununden {quantity} adet cikis "
                f"istendi ama mevcut stok {previous_quantity}."
            )
        new_quantity = previous_quantity - quantity
    else:
        new_quantity = previous_quantity + quantity

    product.stock_quantity = new_quantity

    movement = StockMovement(
        company_id=current_user.company_id,
        product_id=product.id,
        movement_type=movement_type,
        quantity=quantity,
        previous_quantity=previous_quantity,
        new_quantity=new_quantity,
        reference_type=reference_type,
        reference_id=reference_id,
        note=note,
        changed_by_user_id=current_user.id,
    )
    db.add(movement)
    return product, movement


async def record_stock_movement(
    db: AsyncSession,
    product_id: uuid.UUID,
    movement_type: Literal["in", "out"],
    quantity: int,
    current_user: User,
    *,
    reference_type: str | None = None,
    reference_id: uuid.UUID | None = None,
    note: str | None = None,
) -> StockMovement:
    """`Product.stock_quantity`'yi guncellemenin TEK mesru yolu (tek basina,
    kendi transaction'ini kapatan surum). `apply_stock_movement`'i cagirir ve
    commit eder — manuel giris/cikis endpoint'i (Faz 13) bunu kullanir."""
    try:
        product, movement = await apply_stock_movement(
            db,
            product_id,
            movement_type,
            quantity,
            current_user,
            reference_type=reference_type,
            reference_id=reference_id,
            note=note,
        )
        # Faz 22: düşük stok bildirimi. SADECE eşik bu işlemle YENİ geçildiyse
        # (previous > eşik >= new) — böylece eşiğin altındayken yapılan her
        # ek çıkış tekrar tekrar bildirim spam'i üretmez. Aynı transaction'da.
        if (
            movement.new_quantity <= product.min_stock_level
            and movement.previous_quantity > product.min_stock_level
        ):
            await notification_service.create_notification(
                db,
                company_id=current_user.company_id,
                notification_type="low_stock",
                title="Düşük stok",
                message=(
                    f"'{product.name}' stoğu eşiğin altına düştü "
                    f"({movement.new_quantity} ≤ {product.min_stock_level})."
                ),
                recipient_role=RoleName.FIRMA_ADMINI.value,
                reference_type="product",
                reference_id=product.id,
            )
        await db.commit()
    except Exception:
        await db.rollback()
        raise
    await db.refresh(movement)
    return movement


async def list_stock_movements(
    db: AsyncSession,
    current_user: User,
    product_id: uuid.UUID,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[StockMovement]:
    # Urunun bu firmaya ait oldugunu dogrular (404 tenant-scoped kontrolu).
    product_stmt = apply_tenant_scope(
        select(Product.id).where(Product.id == product_id), Product, current_user
    )
    if (await db.execute(product_stmt)).scalar_one_or_none() is None:
        raise NotFoundError("Urun bulunamadi.")

    stmt = (
        apply_tenant_scope(
            select(StockMovement).where(StockMovement.product_id == product_id),
            StockMovement,
            current_user,
        )
        .order_by(StockMovement.created_at)
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())
