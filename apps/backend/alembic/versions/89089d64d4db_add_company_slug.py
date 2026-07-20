"""add company slug

Revision ID: 89089d64d4db
Revises: 79989d67070e
Create Date: 2026-07-20 22:00:00.000000

NOT: Faz 6'daki migration gibi bu da elle yazilmistir (PostgreSQL bu ortamda
kurulu degil, autogenerate canli baglantiya ihtiyac duyar). Statik olarak
dogrulandi: dosya hatasiz import edildi, revizyon zinciri dogru.

`slug`, gecici bir server_default ("") ile eklenir (olasi mevcut satirlarin
NOT NULL kisitini ihlal etmemesi icin), sonra bu server_default kaldirilir
— boylece ORM modelindeki (Company.slug, Python-side default'suz,
nullable=False) tanimla DDL sonucu birebir eslesir.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "89089d64d4db"
down_revision: Union[str, Sequence[str], None] = "79989d67070e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "companies", sa.Column("slug", sa.String(), nullable=False, server_default="")
    )
    op.create_index("ix_companies_slug", "companies", ["slug"], unique=True)
    op.alter_column("companies", "slug", server_default=None)


def downgrade() -> None:
    op.drop_index("ix_companies_slug", table_name="companies")
    op.drop_column("companies", "slug")
