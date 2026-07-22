"""product.read/product.manage permissions

Revision ID: ac2e0d37d232
Revises: 63414f8c85d3
Create Date: 2026-07-22 10:30:00.000000

Faz 12 izin ayrimi (Faz 10'daki customer.read/customer.manage deseniyle
tutarli): operator urunleri gorebilir (siparis alirken fiyat/urun secimi
icin gerekli) ama duzenleyemez; firma_admini her ikisini de yapabilir.

Faz 6 seed data'sinda operator'e "product.view" verilmisti — bu, Faz 10'da
netlesen "resource.read" adlandirma kuralina (customer.read, employee.manage
vb.) aykiri kalmisti. Bu migration:
- operator: "product.view" KALDIRILIR, "product.read" eklenir.
- firma_admini: zaten sahip oldugu "product.manage"e ek olarak
  "product.read" de eklenir (require_permission tam string eslesmesi
  yaptigi icin "manage" izni "read" istegini otomatik kapsamiyor).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "ac2e0d37d232"
down_revision: Union[str, Sequence[str], None] = "63414f8c85d3"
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

    operator_permissions = [p for p in _get_permissions(bind, "operator") if p != "product.view"]
    if "product.read" not in operator_permissions:
        operator_permissions.append("product.read")
    _set_permissions(bind, "operator", operator_permissions)

    firma_admini_permissions = _get_permissions(bind, "firma_admini")
    if "product.read" not in firma_admini_permissions:
        firma_admini_permissions.append("product.read")
    _set_permissions(bind, "firma_admini", firma_admini_permissions)


def downgrade() -> None:
    bind = op.get_bind()

    operator_permissions = [p for p in _get_permissions(bind, "operator") if p != "product.read"]
    if "product.view" not in operator_permissions:
        operator_permissions.append("product.view")
    _set_permissions(bind, "operator", operator_permissions)

    firma_admini_permissions = [
        p for p in _get_permissions(bind, "firma_admini") if p != "product.read"
    ]
    _set_permissions(bind, "firma_admini", firma_admini_permissions)
