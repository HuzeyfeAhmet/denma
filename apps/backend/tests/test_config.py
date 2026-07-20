import pytest

from src.core.config import Settings, _validate_production_secrets, get_settings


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


def test_production_rejects_default_jwt_secret():
    settings = Settings(app_env="production", jwt_secret_key="changeme-dev-only-secret-key-min-32-bytes-long")
    with pytest.raises(RuntimeError, match="jwt_secret_key"):
        _validate_production_secrets(settings)


def test_production_rejects_default_postgres_password():
    settings = Settings(app_env="production", postgres_password="changeme")
    with pytest.raises(RuntimeError, match="postgres_password"):
        _validate_production_secrets(settings)


def test_production_accepts_real_secrets():
    settings = Settings(
        app_env="production",
        jwt_secret_key="a-real-randomly-generated-secret-key-not-the-default",
        postgres_password="a-real-db-password",
    )
    _validate_production_secrets(settings)  # raise etmemeli


def test_development_allows_default_secrets():
    settings = Settings(app_env="development")
    _validate_production_secrets(settings)  # raise etmemeli
