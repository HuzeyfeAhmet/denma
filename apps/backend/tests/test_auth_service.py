import uuid
from types import SimpleNamespace

import pytest

from src.core.exceptions import ConfigurationError, UnauthorizedError
from src.core.security import hash_password
from src.schemas.auth import RegisterCompanyRequest
from src.services import auth_service

# Bu testler gercek bir PostgreSQL yerine sahte (in-memory) bir AsyncSession
# kullanir; bu ortamda PostgreSQL kurulu olmadigi icin servis mantigi bu
# seviyede dogrulanmistir (bkz. docs/auth-flow.md "Dogrulama Durumu").


class _FakeResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class _FakeSession:
    def __init__(self, execute_results=None):
        self._execute_results = list(execute_results or [])
        self.added = []
        self.committed = False
        self.flushed = False

    async def execute(self, *_args, **_kwargs):
        if not self._execute_results:
            raise AssertionError("Beklenenden fazla db.execute() cagrisi yapildi")
        return self._execute_results.pop(0)

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        self.flushed = True

    async def commit(self):
        self.committed = True

    def begin(self):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return None


def _make_user(*, company_id, email, password, role_name, is_active=True, company_is_active=True):
    role = SimpleNamespace(id=uuid.uuid4(), name=role_name)
    company = SimpleNamespace(is_active=company_is_active) if company_id is not None else None
    return SimpleNamespace(
        id=uuid.uuid4(),
        company_id=company_id,
        company=company,
        email=email,
        hashed_password=hash_password(password),
        is_active=is_active,
        role=role,
        role_id=role.id,
        last_login_at=None,
    )


def test_slugify_transliterates_turkish_characters():
    assert auth_service.slugify("Ahmet Su Bayii Şşç") == "ahmet-su-bayii-ssc"


@pytest.mark.asyncio
async def test_register_company_creates_company_and_user_and_returns_tokens():
    role = SimpleNamespace(id=uuid.uuid4(), name="firma_admini")
    db = _FakeSession(execute_results=[_FakeResult(None), _FakeResult(role)])

    payload = RegisterCompanyRequest(
        company_name="Ahmet Su Bayii",
        admin_email="ahmet@example.com",
        admin_password="sifre1234",
        admin_full_name="Ahmet Yilmaz",
    )

    response = await auth_service.register_company(db, payload)

    assert response.token_type == "bearer"
    assert response.access_token
    assert response.refresh_token
    assert len(db.added) == 2
    assert db.added[0].slug == "ahmet-su-bayii"
    assert db.added[1].email == "ahmet@example.com"


@pytest.mark.asyncio
async def test_register_company_raises_when_firma_admini_role_missing():
    db = _FakeSession(execute_results=[_FakeResult(None), _FakeResult(None)])
    payload = RegisterCompanyRequest(
        company_name="Ahmet Su Bayii",
        admin_email="ahmet@example.com",
        admin_password="sifre1234",
        admin_full_name="Ahmet Yilmaz",
    )

    with pytest.raises(ConfigurationError):
        await auth_service.register_company(db, payload)


@pytest.mark.asyncio
async def test_login_with_unknown_company_slug_raises_unauthorized():
    db = _FakeSession(execute_results=[_FakeResult(None)])

    with pytest.raises(UnauthorizedError):
        await auth_service.login(
            db, company_slug="bilinmeyen-firma", email="x@example.com", password="sifre1234"
        )


@pytest.mark.asyncio
async def test_login_success_within_company_scope():
    company = SimpleNamespace(id=uuid.uuid4(), slug="ahmet-su-bayii")
    user = _make_user(
        company_id=company.id, email="ahmet@example.com", password="dogru-sifre1", role_name="firma_admini"
    )
    db = _FakeSession(execute_results=[_FakeResult(company), _FakeResult(user)])

    response = await auth_service.login(
        db, company_slug="ahmet-su-bayii", email="ahmet@example.com", password="dogru-sifre1"
    )

    assert response.token_type == "bearer"
    assert db.committed is True


@pytest.mark.asyncio
async def test_login_super_admin_scope_when_no_company_slug():
    user = _make_user(
        company_id=None, email="admin@platform.com", password="guclu-sifre1", role_name="super_admin"
    )
    db = _FakeSession(execute_results=[_FakeResult(user)])

    response = await auth_service.login(
        db, company_slug=None, email="admin@platform.com", password="guclu-sifre1"
    )

    assert response.access_token


@pytest.mark.asyncio
async def test_login_wrong_password_raises_unauthorized():
    user = _make_user(
        company_id=None, email="x@example.com", password="dogru-sifre1", role_name="operator"
    )
    db = _FakeSession(execute_results=[_FakeResult(user)])

    with pytest.raises(UnauthorizedError):
        await auth_service.login(
            db, company_slug=None, email="x@example.com", password="yanlis-sifre1"
        )


@pytest.mark.asyncio
async def test_login_unknown_user_raises_unauthorized():
    db = _FakeSession(execute_results=[_FakeResult(None)])

    with pytest.raises(UnauthorizedError):
        await auth_service.login(
            db, company_slug=None, email="yok@example.com", password="sifre1234"
        )


@pytest.mark.asyncio
async def test_login_inactive_user_raises_unauthorized():
    user = _make_user(
        company_id=None,
        email="pasif@example.com",
        password="sifre1234",
        role_name="operator",
        is_active=False,
    )
    db = _FakeSession(execute_results=[_FakeResult(user)])

    with pytest.raises(UnauthorizedError):
        await auth_service.login(
            db, company_slug=None, email="pasif@example.com", password="sifre1234"
        )


@pytest.mark.asyncio
async def test_refresh_tokens_rejects_invalid_token():
    db = _FakeSession(execute_results=[])

    with pytest.raises(UnauthorizedError):
        await auth_service.refresh_tokens(db, "gecersiz-token")


@pytest.mark.asyncio
async def test_refresh_tokens_returns_new_token_pair_for_valid_refresh_token():
    from src.core.security import create_refresh_token

    user = _make_user(
        company_id=None, email="ahmet@example.com", password="sifre1234", role_name="firma_admini"
    )
    refresh_token = create_refresh_token(user_id=user.id)
    db = _FakeSession(execute_results=[_FakeResult(user)])

    response = await auth_service.refresh_tokens(db, refresh_token)

    assert response.access_token
    assert response.refresh_token
