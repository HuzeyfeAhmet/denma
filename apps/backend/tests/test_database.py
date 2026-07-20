import pytest

from src.core.config import get_settings
from src.core.database import build_database_url, get_db


def test_build_database_url_uses_test_suffix_when_app_env_is_test(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("POSTGRES_DB", "platform_db")
    # get_settings() lru_cache'lidir; onceki testlerin (or. src.main import'unun)
    # cache'ledigi Settings'i degil, yeni env degerlerini gormek icin temizlenir.
    get_settings.cache_clear()
    try:
        url = build_database_url()
        assert url.endswith("/platform_db_test")
        assert url.startswith("postgresql+asyncpg://")
    finally:
        get_settings.cache_clear()


class _FakeSession:
    def __init__(self) -> None:
        self.closed = False

    async def __aenter__(self) -> "_FakeSession":
        return self

    async def __aexit__(self, *exc_info) -> None:
        self.closed = True


@pytest.mark.asyncio
async def test_get_db_yields_a_session_and_closes_it(monkeypatch):
    fake_session = _FakeSession()

    def _fake_session_factory() -> _FakeSession:
        return fake_session

    monkeypatch.setattr("src.core.database.SessionLocal", _fake_session_factory)

    generator = get_db()
    session = await generator.__anext__()
    assert session is fake_session
    assert session.closed is False

    with pytest.raises(StopAsyncIteration):
        await generator.__anext__()

    assert fake_session.closed is True
