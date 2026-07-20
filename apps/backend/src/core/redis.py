import redis.asyncio as redis

from src.core.config import get_settings


def get_redis_client() -> redis.Redis:
    settings = get_settings()
    return redis.Redis(host=settings.redis_host, port=settings.redis_port, decode_responses=True)


async def ping_redis() -> bool:
    client = get_redis_client()
    try:
        return bool(await client.ping())
    finally:
        await client.aclose()
