from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Kok dizindeki .env dosyasi kullanilir: docker-compose ve tum servisler (backend, web-panel,
# postgres, redis) ayni .env'i paylasir (bkz. Faz 3, docs/docker-setup.md). Backend'e ozel bir
# apps/backend/.env kullanmak, ayni degerlerin iki yerde tutulmasina yol acardi.
_ROOT_ENV_FILE = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ROOT_ENV_FILE) if _ROOT_ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "su-tup-bayii-backend"
    log_level: str = "INFO"

    # Faz 5'te (Veritabani Altyapisi) kullanilacak; simdiden eklenmesinin nedeni Faz 5'te
    # config dosyasina geri donulmesini engellemektir.
    postgres_user: str = "platform_user"
    postgres_password: str = "changeme"
    postgres_db: str = "platform_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5433

    # Faz 5 - SQLAlchemy async engine pool ayarlari.
    db_pool_size: int = 5
    db_max_overflow: int = 10

    # Faz 5+ icin (cache/queue); ayni gerekce.
    redis_host: str = "localhost"
    redis_port: int = 6380

    # Faz 7 - JWT (bkz. docs/architecture-decisions.md "JWT Token Tasarimi").
    jwt_secret_key: str = "changeme-dev-only-secret-key-min-32-bytes-long"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7


@lru_cache
def get_settings() -> Settings:
    return Settings()
