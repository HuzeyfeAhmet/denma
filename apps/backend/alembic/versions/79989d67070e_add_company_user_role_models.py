"""add company, user, role models

Revision ID: 79989d67070e
Revises: 515ddc489b2d
Create Date: 2026-07-20 21:00:00.000000

NOT: Bu migration `alembic revision --autogenerate` ile DEGIL, elle yazilmistir.
Sebep: bu gelistirme ortaminda PostgreSQL kurulu degildir ve autogenerate,
mevcut sema ile modeller arasinda fark (diff) cikarabilmek icin gercek bir
veritabani baglantisina ihtiyac duyar (bkz. docs/database-architecture.md,
docs/phase-plan.md Faz 6 notu). Bu dosyanin icerigi, src/models/ altindaki
Company/User/Role modellerinin DDL karsiligini elle yansitir.

PostgreSQL kurulduktan sonra yapilmasi gerekenler:
1. `uv run alembic upgrade head` ile bu migration uygulanir.
2. `uv run alembic revision --autogenerate -m "drift check"` calistirilir;
   modellerle sema arasinda fark yoksa BOS bir migration uretilmelidir. Fark
   varsa (ornegin index/constraint adlandirmasi autogenerate'in urettiginden
   farkliysa) bu dosya elle duzeltilmeli ve drift-check migration'i silinmelidir.
"""

import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "79989d67070e"
down_revision: Union[str, Sequence[str], None] = "515ddc489b2d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Faz 6 seed data: sistem geneli sablon roller (company_id=NULL).
# Bkz. docs/data-model.md "Seed Data". UUID'ler sabittir, boylece upgrade/downgrade
# tekrar calistirildiginda ayni kayitlar uretilir.
SUPER_ADMIN_ROLE_ID = uuid.UUID("f439cfe7-8872-4694-a3c5-6a1a35c7b12c")
FIRMA_ADMINI_ROLE_ID = uuid.UUID("2ae91909-8193-4eeb-b777-6548ea1a68fb")
OPERATOR_ROLE_ID = uuid.UUID("be37656b-8ea4-4be9-9c88-c452c8b4eae4")
TESLIMATCI_ROLE_ID = uuid.UUID("ac58c3a7-626a-4f77-9cbb-b37c9884f8c7")


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "settings", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )

    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "company_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("companies.id"),
            nullable=True,
        ),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column(
            "permissions",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.UniqueConstraint("company_id", "name", name="uq_roles_company_id_name"),
    )
    op.create_index("ix_roles_company_id", "roles", ["company_id"])

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "company_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("companies.id"),
            nullable=True,
        ),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("hashed_password", sa.String(), nullable=False),
        sa.Column("full_name", sa.String(), nullable=False),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column(
            "role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id"), nullable=False
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("company_id", "email", name="uq_users_company_id_email"),
    )
    op.create_index("ix_users_company_id", "users", ["company_id"])

    roles_table = sa.table(
        "roles",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("company_id", postgresql.UUID(as_uuid=True)),
        sa.column("name", sa.String()),
        sa.column("description", sa.String()),
        sa.column("permissions", postgresql.JSONB()),
    )
    op.bulk_insert(
        roles_table,
        [
            {
                "id": SUPER_ADMIN_ROLE_ID,
                "company_id": None,
                "name": "super_admin",
                "description": "Tum firmalari yonetebilen sistem yoneticisi",
                "permissions": ["*"],
            },
            {
                "id": FIRMA_ADMINI_ROLE_ID,
                "company_id": None,
                "name": "firma_admini",
                "description": "Bir firmanin tum operasyonlarini yoneten rol",
                "permissions": [
                    "employee.manage",
                    "product.manage",
                    "stock.manage",
                    "customer.manage",
                    "order.manage",
                    "driver.manage",
                    "finance.view",
                    "ai_settings.manage",
                ],
            },
            {
                "id": OPERATOR_ROLE_ID,
                "company_id": None,
                "name": "operator",
                "description": "Gunluk operasyonlari yuruten rol",
                "permissions": [
                    "order.manage",
                    "customer.manage",
                    "product.view",
                    "stock.view",
                ],
            },
            {
                "id": TESLIMATCI_ROLE_ID,
                "company_id": None,
                "name": "teslimatci",
                "description": "Teslimat operasyonlarini yuruten rol",
                "permissions": ["order.view", "delivery.manage"],
            },
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_users_company_id", table_name="users")
    op.drop_table("users")
    op.drop_index("ix_roles_company_id", table_name="roles")
    op.drop_table("roles")
    op.drop_table("companies")
