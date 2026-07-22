"""stock.manage/stock.read permissions

Revision ID: d3f9a1c4b6e2
Revises: 7dddf22374ca
Create Date: 2026-07-22 22:45:00.000000

Faz 13: operator mal kabul edebilmeli (giris hareketi) VE cikis (sayim
duzeltmesi, hasar/kayip) yapabilmeli — proje tanimindaki "operator sipariş
yönetebilir" günlük operasyonun doğal bir parçası. Bu yüzden `stock.manage`
hem operator hem firma_admini'ye verilir (customer.create'teki gibi,
customer.manage'in aksine — bkz. ADR-021 gerekçesiyle ayni desen).
`stock.read` de her ikisine verilir (gecmisi gormek icin).

Faz 6 seed data'sinda operator'e ayrica hatali bir "stock.view" izni
verilmisti (Faz 10/ADR-021 ve Faz 12/ADR-026'daki "product.view" ile ayni
sinif tutarsizlik — "resource.read" adlandirma kurali netlesmeden yazilmis).
Bu migration bunu da duzeltir: operator'den "stock.view" kaldirilir, artik
gereksizdir cunku "stock.read" ayni yetkiyi dogru adla kapsiyor.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d3f9a1c4b6e2"
down_revision: Union[str, Sequence[str], None] = "7dddf22374ca"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_roles_table = sa.table(
    "roles",
    sa.column("name", sa.String()),
    sa.column("permissions", postgresql.JSONB()),
)


def _get_permissions(bind, role_name: str) -> list[str]:
    result = bind.execute(sa.select(_roles_table.c.permissions).where(_roles_table.c.name == role_name))
    return list(result.scalar_one())


def _set_permissions(bind, role_name: str, permissions: list[str]) -> None:
    bind.execute(
        _roles_table.update().where(_roles_table.c.name == role_name).values(permissions=permissions)
    )


def _add_permissions(bind, role_name: str, new_permissions: list[str]) -> None:
    current = _get_permissions(bind, role_name)
    for permission in new_permissions:
        if permission not in current:
            current.append(permission)
    _set_permissions(bind, role_name, current)


def _remove_permissions(bind, role_name: str, permissions_to_remove: list[str]) -> None:
    current = [p for p in _get_permissions(bind, role_name) if p not in permissions_to_remove]
    _set_permissions(bind, role_name, current)


def upgrade() -> None:
    bind = op.get_bind()
    _add_permissions(bind, "operator", ["stock.manage", "stock.read"])
    _remove_permissions(bind, "operator", ["stock.view"])
    _add_permissions(bind, "firma_admini", ["stock.manage", "stock.read"])


def downgrade() -> None:
    bind = op.get_bind()
    _remove_permissions(bind, "operator", ["stock.manage", "stock.read"])
    _add_permissions(bind, "operator", ["stock.view"])
    _remove_permissions(bind, "firma_admini", ["stock.manage", "stock.read"])
