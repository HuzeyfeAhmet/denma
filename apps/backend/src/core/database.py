from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import get_settings


def build_database_url() -> str:
    settings = get_settings()
    # APP_ENV=test iken ayri bir veritabanina baglanir, boylece testler gercek
    # gelistirme veritabanini kirletmez (bkz. docs/database-architecture.md).
    db_name = settings.postgres_db if settings.app_env != "test" else f"{settings.postgres_db}_test"
    return (
        f"postgresql+asyncpg://{settings.postgres_user}:{settings.postgres_password}"
        f"@{settings.postgres_host}:{settings.postgres_port}/{db_name}"
    )


def _build_engine() -> AsyncEngine:
    settings = get_settings()
    return create_async_engine(
        build_database_url(),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
    )


engine: AsyncEngine = _build_engine()

SessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session
