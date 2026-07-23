"""finance.manage/finance.view permissions (firma_admini only)

Revision ID: c1d2e3f4a5b6
Revises: b9b613cc3bf9
Create Date: 2026-07-23 14:10:00.000000

Faz 17: Finans modulu SADECE firma_admini'ye acilir. Proje tanimi "Operator:
sadece siparis yonetebilir" dedigi icin operator'e finance.* VERILMEZ (bkz.
tests/test_finance_permissions.py).

Faz 6 seed data'sinda firma_admini'de zaten "finance.view" vardi; bu migration
eksik olan "finance.manage"i ekler (ve idempotent olsun diye finance.view'i de
garantiler). operator'e HICBIR finance izni eklenmez.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c1d2e3f4a5b6"
down_revision: Union[str, Sequence[str], None] = "b9b613cc3bf9"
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
    perms = _get_permissions(bind, "firma_admini")
    for permission in ("finance.manage", "finance.view"):
        if permission not in perms:
            perms.append(permission)
    _set_permissions(bind, "firma_admini", perms)


def downgrade() -> None:
    bind = op.get_bind()
    # finance.view Faz 6 seed data'sindan geliyordu — dusurulmez; sadece bu
    # migration'in ekledigi finance.manage geri alinir.
    perms = [p for p in _get_permissions(bind, "firma_admini") if p != "finance.manage"]
    _set_permissions(bind, "firma_admini", perms)
