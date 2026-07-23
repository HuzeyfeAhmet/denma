"""delivery.view_own/delivery.mark_delivered permissions (teslimatci only)

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-07-23 15:40:00.000000

Faz 19: `teslimatci` rolüne İLK KEZ gerçek izin tanımlanıyor (Faz 6'dan beri
rol vardı ama hiçbir izni yoktu). İki yeni, DAR kapsamlı izin — sadece
teslimatci'ye:
- delivery.view_own    : kendine atanan siparişleri görebilir
- delivery.mark_delivered : kendine atanan OUT_FOR_DELIVERY siparişini
  DELIVERED yapabilir (ince-taneli sahiplik/durum kısıtı servis katmanında,
  bkz. order_service.update_order_status, docs/delivery-system.md)

firma_admini/operator'ün mevcut order.manage izni DEĞİŞMEZ — zaten her şeyi
yapabiliyorlar (teslimatçı ataması dahil).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "e5f6a7b8c9d0"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c9"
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
    perms = _get_permissions(bind, "teslimatci")
    for permission in ("delivery.view_own", "delivery.mark_delivered"):
        if permission not in perms:
            perms.append(permission)
    _set_permissions(bind, "teslimatci", perms)


def downgrade() -> None:
    bind = op.get_bind()
    perms = [
        p
        for p in _get_permissions(bind, "teslimatci")
        if p not in ("delivery.view_own", "delivery.mark_delivered")
    ]
    _set_permissions(bind, "teslimatci", perms)
