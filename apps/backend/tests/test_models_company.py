from sqlalchemy import inspect
from sqlalchemy.dialects.postgresql import JSONB

from src.core.base_model import TenantMixin
from src.models.company import Company


def test_company_does_not_inherit_tenant_mixin():
    assert not issubclass(Company, TenantMixin)
    mapper = inspect(Company)
    assert "company_id" not in {c.name for c in mapper.columns}


def test_company_has_expected_columns():
    mapper = inspect(Company)
    columns = {c.name for c in mapper.columns}
    assert {"id", "name", "settings", "is_active", "created_at", "updated_at"} <= columns


def test_company_settings_is_jsonb_with_default_empty_dict():
    mapper = inspect(Company)
    settings_column = mapper.columns["settings"]
    assert isinstance(settings_column.type, JSONB)
    assert settings_column.nullable is False

    default_value = settings_column.default.arg
    if callable(default_value):
        # SQLAlchemy, imzasi introspect edilemeyen builtin callable'lari (dict/list)
        # bir context parametresi bekleyen sarmalayiciya cevirir.
        default_value = default_value(None)
    assert default_value == {}
