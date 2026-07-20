# Bu dosya CLAUDE.md'deki "Multi-Tenant Guvenlik Kurali"nin uygulama
# katmanidir. Faz 8'den itibaren yazilacak her repository/servis
# fonksiyonu, ham SQLAlchemy company_id filtresi yazmak yerine bu
# moduldeki yardimcilari KULLANMAK ZORUNDADIR.
from __future__ import annotations

from typing import Any, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.base_model import Base, TenantMixin, TenantScopedBase
from src.models.user import User

# TenantScopedBase'e (Base+TenantMixin birlesimi) baglanir, sadece Base'e degil.
# Boylece apply_tenant_scope(stmt, Company, ...) gibi company_id'si olmayan
# bir modelle yanlis cagri, runtime'daki TypeError'dan ONCE, statik tip
# kontrolunde (mypy/pyright) yakalanir (review bulgusu — bkz.
# docs/multi-tenant-architecture.md).
ModelT = TypeVar("ModelT", bound=TenantScopedBase)


def apply_tenant_scope(
    stmt: Select[Any],
    model: type[ModelT],
    current_user: User,
    *,
    allow_cross_tenant: bool = False,
) -> Select[Any]:
    """Bir SELECT ifadesine otomatik `company_id` filtresi ekler.

    Super Admin (`current_user.company_id is None`) icin bile varsayilan davranis
    FILTRELEMEKTIR (guvenli taraf): `allow_cross_tenant=True` bilincli olarak
    gecilmedikce, super_admin bu fonksiyonla sorgu yaparsa `company_id IS NULL`
    filtresi uygulanir ve sonuc bos doner (super_admin'in kendi company_id'si
    NULL oldugu icin, TenantMixin'li hicbir satirin company_id'si de NULL
    olmayacagindan sonuc kumesi bos kalir). Cross-tenant erisim SADECE
    `allow_cross_tenant=True` ile, bilincli olarak yapilir — bkz.
    docs/multi-tenant-architecture.md.
    """
    if allow_cross_tenant:
        return stmt

    if not issubclass(model, TenantMixin):
        raise TypeError(
            f"{model.__name__} TenantMixin'den turemiyor; apply_tenant_scope "
            "sadece tenant-scoped modeller icin kullanilabilir."
        )

    return stmt.where(model.company_id == current_user.company_id)


class TenantAwareRepository:
    """Faz 8'den itibaren yazilacak repository'lerin miras alacagi taban sinif.

    `get_by_id`/`list_all` gibi ortak metodlar otomatik olarak
    `apply_tenant_scope` kullanir; boylece "her repository kendi filtresini
    elle yazar" riski ortadan kalkar.
    """

    model: type[Base]

    def __init__(self, db: AsyncSession, current_user: User) -> None:
        self.db = db
        self.current_user = current_user

    def _scoped(self, stmt: Select[Any], *, allow_cross_tenant: bool = False) -> Select[Any]:
        return apply_tenant_scope(
            stmt, self.model, self.current_user, allow_cross_tenant=allow_cross_tenant
        )

    async def get_by_id(self, id_: Any) -> Base | None:
        stmt = self._scoped(select(self.model).where(self.model.id == id_))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Base]:
        stmt = self._scoped(select(self.model))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
