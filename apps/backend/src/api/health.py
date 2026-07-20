# TODO(Faz 5): postgres ve redis baglanti kontrolu eklendi (asagida _check_database/_check_redis).
import structlog
from fastapi import APIRouter, Response
from sqlalchemy import text

from src.core.config import get_settings
from src.core.database import SessionLocal
from src.core.redis import ping_redis

router = APIRouter()
logger = structlog.get_logger(__name__)


async def _check_database() -> bool:
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - health-check her hatayi yakalamali
        logger.error("health_check_database_failed", error=str(exc))
        return False


async def _check_redis() -> bool:
    try:
        return await ping_redis()
    except Exception as exc:  # noqa: BLE001
        logger.error("health_check_redis_failed", error=str(exc))
        return False


@router.get("/health")
async def health(response: Response) -> dict:
    settings = get_settings()

    database_ok = await _check_database()
    redis_ok = await _check_redis()
    overall_ok = database_ok and redis_ok

    if not overall_ok:
        response.status_code = 503

    return {
        "status": "ok" if overall_ok else "degraded",
        "app": settings.app_name,
        "env": settings.app_env,
        "checks": {
            "database": "ok" if database_ok else "error",
            "redis": "ok" if redis_ok else "error",
        },
    }
