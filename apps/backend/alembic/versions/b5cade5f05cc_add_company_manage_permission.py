"""add company.manage permission to firma_admini

Revision ID: b5cade5f05cc
Revises: 89089d64d4db
Create Date: 2026-07-20 23:00:00.000000

Faz 9: GET/PATCH /companies/me endpoint'i require_permission("company.manage")
kullaniyor (firma_admini ve super_admin icin). Faz 6 seed data'sinda
firma_admini'nin permissions listesinde bu izin yoktu; bu veri migration'i
onu ekler. super_admin zaten require_permission icinde her zaman gectigi
icin (rol adindan bagimsiz) permissions listesine eklenmesine gerek yok.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b5cade5f05cc"
down_revision: Union[str, Sequence[str], None] = "89089d64d4db"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_roles_table = sa.table(
    "roles",
    sa.column("name", sa.String()),
    sa.column("permissions", postgresql.JSONB()),
)


def upgrade() -> None:
    op.execute(
        """
        UPDATE roles
        SET permissions = permissions || '["company.manage"]'::jsonb
        WHERE name = 'firma_admini'
          AND NOT (permissions @> '["company.manage"]'::jsonb)
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE roles
        SET permissions = (
            SELECT jsonb_agg(perm)
            FROM jsonb_array_elements(permissions) AS perm
            WHERE perm <> '"company.manage"'::jsonb
        )
        WHERE name = 'firma_admini'
        """
    )
