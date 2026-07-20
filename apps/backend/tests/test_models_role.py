from sqlalchemy import UniqueConstraint, inspect
from sqlalchemy.dialects.postgresql import JSONB

from src.models.role import Role


def test_role_permissions_is_jsonb_array_with_default_empty_list():
    mapper = inspect(Role)
    permissions_column = mapper.columns["permissions"]
    assert isinstance(permissions_column.type, JSONB)

    default_value = permissions_column.default.arg
    if callable(default_value):
        # SQLAlchemy, imzasi introspect edilemeyen builtin callable'lari (dict/list)
        # bir context parametresi bekleyen sarmalayiciya cevirir.
        default_value = default_value(None)
    assert default_value == []


def test_role_company_id_is_nullable():
    mapper = inspect(Role)
    company_id_column = mapper.columns["company_id"]
    assert company_id_column.nullable is True


def test_role_has_company_id_name_unique_constraint():
    unique_constraints = [
        c for c in Role.__table__.constraints if isinstance(c, UniqueConstraint)
    ]
    assert any(
        {col.name for col in uc.columns} == {"company_id", "name"} for uc in unique_constraints
    )
