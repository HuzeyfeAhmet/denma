from sqlalchemy import UniqueConstraint, inspect

from src.core.base_model import TenantMixin
from src.models.user import User


def test_user_inherits_tenant_mixin():
    assert issubclass(User, TenantMixin)


def test_user_company_id_is_nullable():
    mapper = inspect(User)
    company_id_column = mapper.columns["company_id"]
    assert company_id_column.nullable is True


def test_user_has_company_id_email_unique_constraint():
    unique_constraints = [
        c for c in User.__table__.constraints if isinstance(c, UniqueConstraint)
    ]
    assert any(
        {col.name for col in uc.columns} == {"company_id", "email"} for uc in unique_constraints
    )


def test_user_role_id_is_required_foreign_key():
    mapper = inspect(User)
    role_id_column = mapper.columns["role_id"]
    assert role_id_column.nullable is False
    assert len(role_id_column.foreign_keys) == 1
    foreign_key = next(iter(role_id_column.foreign_keys))
    assert foreign_key.target_fullname == "roles.id"
