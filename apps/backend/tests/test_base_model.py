from sqlalchemy import inspect
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base_model import Base, TenantMixin


class _SampleTenantModel(Base, TenantMixin):
    """Sadece bu test dosyasi icin: TenantMixin sozlesmesini dogrulamak icin."""

    __tablename__ = "_sample_tenant_models_for_tests"

    name: Mapped[str] = mapped_column()


def test_base_provides_common_columns():
    mapper = inspect(_SampleTenantModel)
    columns = {c.name for c in mapper.columns}
    assert {"id", "created_at", "updated_at", "company_id"} <= columns


def test_id_is_uuid_primary_key():
    mapper = inspect(_SampleTenantModel)
    id_column = mapper.columns["id"]
    assert id_column.primary_key is True


def test_tenant_mixin_company_id_is_not_nullable_and_indexed():
    mapper = inspect(_SampleTenantModel)
    company_id_column = mapper.columns["company_id"]
    assert company_id_column.nullable is False
    assert company_id_column.index is True


def test_tenant_mixin_company_id_references_companies_table():
    mapper = inspect(_SampleTenantModel)
    company_id_column = mapper.columns["company_id"]
    assert len(company_id_column.foreign_keys) == 1
    foreign_key = next(iter(company_id_column.foreign_keys))
    assert foreign_key.target_fullname == "companies.id"
