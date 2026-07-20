# KIRMIZI CIZGI: Company modeli haric, bu projedeki her domain modeli
# TenantMixin'den turemek ZORUNDADIR. Bkz. CLAUDE.md "Multi-Tenant
# Guvenlik Kurali" ve docs/security-and-compliance.md.
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Tum modellerin tureyecegi ortak taban sinif: id, created_at, updated_at."""

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class TenantMixin:
    """Company modeli haric her domain modeli bunu da miras alir (Base ile birlikte).

    Bkz. CLAUDE.md 4.6 (Multi-Tenant Guvenlik Kurali - KIRMIZI CIZGI):
    "Hicbir sorgu, endpoint veya servis fonksiyonu company_id filtresi olmadan
    veri dondurmeyecek."
    """

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id"),
        nullable=False,
        index=True,
    )


class TenantScopedBase(Base, TenantMixin):
    """Base + TenantMixin'in tek bir sinifta birlestirilmis hali.

    core/tenant.py::apply_tenant_scope, `ModelT` TypeVar'ini `Base`'e degil
    bu sinifa baglar — boylece `apply_tenant_scope(stmt, Company, ...)` gibi
    company_id'si olmayan bir modelle yanlis cagri, testte/runtime'da
    `TypeError` ile degil, DAHA ERKEN, statik tip kontrolunde (mypy/pyright)
    yakalanir. Faz 10'dan itibaren tum tenant-scoped modeller (Company haric)
    `(Base, TenantMixin)` yerine bu sinifi miras alir — bkz.
    docs/multi-tenant-architecture.md.
    """

    __abstract__ = True
