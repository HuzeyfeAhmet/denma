from src.core.config import Settings, get_settings


def test_settings_reads_from_env(monkeypatch):
    monkeypatch.setenv("APP_NAME", "test-app")
    monkeypatch.setenv("APP_ENV", "test")
    settings = Settings()
    assert settings.app_name == "test-app"
    assert settings.app_env == "test"


def test_get_settings_is_cached():
    first = get_settings()
    second = get_settings()
    assert first is second


def test_settings_has_postgres_and_redis_fields():
    settings = Settings()
    assert hasattr(settings, "postgres_host")
    assert hasattr(settings, "postgres_port")
    assert hasattr(settings, "redis_host")
    assert hasattr(settings, "redis_port")
