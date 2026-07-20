import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from src.core.base_model import Base, TenantMixin
from src.core.tenant import apply_tenant_scope
from src.models.company import Company
from src.models.user import User

# src/models altindaki tum modelleri kaydettirmek icin (Base.registry.mappers'i
# doldurur) — import etmek yeterli, kullanmaya gerek yok.
import src.models  # noqa: F401


def test_apply_tenant_scope_rejects_non_tenant_mixin_model():
    fake_user = SimpleNamespace(company_id=uuid.uuid4())
    with pytest.raises(TypeError):
        apply_tenant_scope(select(Company), Company, fake_user)


def test_apply_tenant_scope_adds_company_id_filter():
    fake_user = SimpleNamespace(company_id=uuid.uuid4())
    stmt = apply_tenant_scope(select(User), User, fake_user)
    compiled = str(stmt.compile())
    assert "company_id" in compiled


def test_apply_tenant_scope_allow_cross_tenant_returns_statement_unchanged():
    fake_user = SimpleNamespace(company_id=None)
    original_stmt = select(User)
    result_stmt = apply_tenant_scope(original_stmt, User, fake_user, allow_cross_tenant=True)
    # allow_cross_tenant=True icin fonksiyon stmt'i HICBIR filtre eklemeden
    # aynen dondurur (object identity ile dogrulanir).
    assert result_stmt is original_stmt


def test_apply_tenant_scope_default_is_not_cross_tenant():
    fake_user = SimpleNamespace(company_id=uuid.uuid4())
    original_stmt = select(User)
    result_stmt = apply_tenant_scope(original_stmt, User, fake_user)
    assert result_stmt is not original_stmt


def test_every_concrete_model_except_company_inherits_tenant_mixin():
    """CI-guvenceli versiyonu CLAUDE.md 4.6'daki kirmizi cizginin: Company
    haric her mapped model TenantMixin'den turemek ZORUNDADIR. Bu artik
    sadece bir yorum/sozlesme degil, her test calistirmasinda dogrulanan bir
    kural (review bulgusu)."""
    allow_list = {Company}

    concrete_models = [
        mapper.class_
        for mapper in Base.registry.mappers
        if not mapper.class_.__dict__.get("__abstract__", False)
    ]

    assert concrete_models, "Hic mapped model bulunamadi; src.models import edildi mi?"

    violations = [
        model.__name__
        for model in concrete_models
        if model not in allow_list and not issubclass(model, TenantMixin)
    ]

    assert violations == [], (
        f"Su modeller TenantMixin'den turemiyor ve allow-list'te de degil: {violations}. "
        "Company disinda her model TenantMixin'den turemek zorundadir (bkz. CLAUDE.md 4.6)."
    )
