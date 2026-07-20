"""customer.read/customer.create permissions

Revision ID: 2f1a6ea3364c
Revises: 231f3fbd1cc8
Create Date: 2026-07-21 00:30:00.000000

Faz 10 AÇIK KARAR: operator sadece musteri gorebilir ve olusturabilir
(customer.read, customer.create) — duzenleme/pasiflestirme SADECE
firma_admini (customer.manage). Faz 6 seed data'sinda operator'e yanlislikla
tam customer.manage verilmisti (proje tanimindaki "Operator: sadece siparis
yonetebilir" ile celisiyordu, ama siparis alabilmesi icin musteriyi
gorebilmesi/olusturabilmesi gerekiyor — bkz. docs/architecture-decisions.md).

Bu veri migration'i:
- firma_admini: customer.read ve customer.create eksikse ekler (customer.manage
  zaten vardi, kaliyor — "manage = full CRUD").
- operator: customer.manage KALDIRILIR, customer.read + customer.create eklenir.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2f1a6ea3364c"
down_revision: Union[str, Sequence[str], None] = "231f3fbd1cc8"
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


def upgrade() -> None:
    bind = op.get_bind()

    firma_admini_permissions = _get_permissions(bind, "firma_admini")
    for perm in ("customer.read", "customer.create"):
        if perm not in firma_admini_permissions:
            firma_admini_permissions.append(perm)
    _set_permissions(bind, "firma_admini", firma_admini_permissions)

    operator_permissions = [p for p in _get_permissions(bind, "operator") if p != "customer.manage"]
    for perm in ("customer.read", "customer.create"):
        if perm not in operator_permissions:
            operator_permissions.append(perm)
    _set_permissions(bind, "operator", operator_permissions)


def downgrade() -> None:
    bind = op.get_bind()

    firma_admini_permissions = [
        p for p in _get_permissions(bind, "firma_admini") if p not in ("customer.read", "customer.create")
    ]
    _set_permissions(bind, "firma_admini", firma_admini_permissions)

    operator_permissions = [
        p for p in _get_permissions(bind, "operator") if p not in ("customer.read", "customer.create")
    ]
    if "customer.manage" not in operator_permissions:
        operator_permissions.append("customer.manage")
    _set_permissions(bind, "operator", operator_permissions)
