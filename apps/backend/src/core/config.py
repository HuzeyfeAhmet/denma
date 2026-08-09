from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Kok dizindeki .env dosyasi kullanilir: docker-compose ve tum servisler (backend, web-panel,
# postgres, redis) ayni .env'i paylasir (bkz. Faz 3, docs/docker-setup.md). Backend'e ozel bir
# apps/backend/.env kullanmak, ayni degerlerin iki yerde tutulmasina yol acardi.
#
# Faz 15.5 checkpoint bulgusu: onceki sabit `parents[4]` indeksi yalniz host kaynak
# yerlesiminde (apps/backend/src/core/config.py) dogruydu. Docker imajinda kod
# /app/src/core/config.py'ye kopyalandigindan parents[4] IndexError firlatiyor ve
# backend import anında cokuyordu. Ustte .env aranarak her iki yerlesim de desteklenir;
# Docker'da .env dosyasi yoktur (degerler compose'dan env olarak enjekte edilir) -> None.
def _find_root_env_file() -> str | None:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / ".env"
        if candidate.exists():
            return str(candidate)
    return None


_ROOT_ENV_FILE = _find_root_env_file()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ROOT_ENV_FILE,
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

    # Faz 23 - Asterisk ARI (Asterisk REST Interface). Backend, Asterisk'e bu
    # HTTP/WebSocket arayuzuyle baglanir. Sifre .env'den gelir; asla koda
    # yazilmaz (bkz. docs/telephony-architecture.md, ADR-039). ari_app, Asterisk
    # dialplan'inda Stasis() ile eslesen uygulama adidir.
    ari_base_url: str = "http://asterisk:8088"
    ari_user: str = "backend"
    ari_password: str = "changeme-ari-dev-only"
    ari_app: str = "su-tup-bayii"


# Bu placeholder degerler production'da KESINLIKLE kullanilmamalidir (bkz.
# CLAUDE.md 4.7 "Varsayilan/placeholder secrets'i commit etme"). Gercek deger
# .env uzerinden gelmiyorsa (orn. .env dosyasi deploy edilmemis), uygulama
# sessizce bu degerlerle ayaga kalkip kimligi tahmin edilebilir bir secret'la
# calisirdi — bu yuzden production'da bu durum boot'ta sert bir hata olarak
# yukseltilir (review bulgusu, bkz. docs/security-and-compliance.md).
_DEFAULT_SECRET_FIELDS = {
    "jwt_secret_key": "changeme-dev-only-secret-key-min-32-bytes-long",
    "postgres_password": "changeme",
}


def _validate_production_secrets(settings: Settings) -> None:
    if settings.app_env != "production":
        return

    leaked_defaults = [
        field for field, default in _DEFAULT_SECRET_FIELDS.items() if getattr(settings, field) == default
    ]
    if leaked_defaults:
        raise RuntimeError(
            "Production ortaminda varsayilan/placeholder secret degerleri kullanilamaz: "
            f"{', '.join(leaked_defaults)}. Bu alanlari .env uzerinden gercek degerlerle "
            "doldurun (bkz. docs/security-and-compliance.md)."
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    _validate_production_secrets(settings)
    return settings
