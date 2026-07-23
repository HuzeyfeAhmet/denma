"""report.manage/report.view permissions (firma_admini only)

Revision ID: d4e5f6a7b8c9
Revises: f2a9a305cac6
Create Date: 2026-07-23 15:00:00.000000

Faz 18: Gün sonu raporu finans verisi içerir; bu yüzden Faz 17'deki finans
kısıtıyla tutarlı olarak SADECE firma_admini'ye açılır. operator'e report.*
VERILMEZ (bkz. tests/test_daily_report_permissions.py).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "f2a9a305cac6"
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
    for permission in ("report.manage", "report.view"):
        if permission not in perms:
            perms.append(permission)
    _set_permissions(bind, "firma_admini", perms)


def downgrade() -> None:
    bind = op.get_bind()
    perms = [
        p for p in _get_permissions(bind, "firma_admini") if p not in ("report.manage", "report.view")
    ]
    _set_permissions(bind, "firma_admini", perms)
