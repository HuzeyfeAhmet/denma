"""order.create/order.read/order.manage permissions

Revision ID: a1b2c3d4e5f6
Revises: 7025ac1ce96c
Create Date: 2026-07-22 23:15:00.000000

Faz 14: proje tanimindaki "Operator: sadece siparis yonetebilir" ifadesi
uyarinca operator'e TAM siparis yetkisi verilir (musteri/urun modullerindeki
read/manage ayriminin aksine — stock.manage'teki ile ayni desen, bkz.
docs/order-management.md). Faz 6 seed data'sinda operator VE firma_admini
zaten "order.manage" izinlerine sahipti; bu migration eksik olan
"order.create"/"order.read"'i her ikisine de ekler (require_permission tam
string eslesmesi yaptigi icin "manage" izni "create"/"read" istegini
otomatik kapsamiyor — bkz. ADR-021/ADR-026/Faz 13 ile ayni gerekce).

NOT: teslimatci rolundeki hatali/eski "order.view" izni bu migration'da
BILEREK dokunulmadan birakildi — Faz 19'da teslimatcinin SADECE KENDI
siparislerini gorebilmesi gerekecek (tam order.read degil), bu yuzden
"order.view" -> "order.read" donusumu simdiden yapilirsa teslimatciya
YANLISLIKLA tum firmanin siparislerini gorme yetkisi verilmis olurdu. Bu
kasitli bir erteleme, unutkanlik degildir (bkz. docs/order-management.md
Faz 19 notu).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "7025ac1ce96c"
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
    _add_permissions(bind, "operator", ["order.create", "order.read", "order.manage"])
    _add_permissions(bind, "firma_admini", ["order.create", "order.read", "order.manage"])


def downgrade() -> None:
    bind = op.get_bind()
    # order.manage Faz 6 seed data'sindan geldigi icin dusurulmez, sadece bu
    # migration'in eklediklerini geri alir.
    _remove_permissions(bind, "operator", ["order.create", "order.read"])
    _remove_permissions(bind, "firma_admini", ["order.create", "order.read"])
