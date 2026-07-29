import redis.asyncio as redis

from src.core.config import get_settings


def get_redis_client() -> redis.Redis:
    settings = get_settings()
    # socket_connect_timeout: Redis erişilemezse istek 49sn takılmak yerine hızlıca
    # başarısız olur (Faz 22 "bağlantı sorunlarına dikkatli ol"). socket_timeout
    # BİLEREK verilmez — pub/sub aboneliği mesaj beklerken uzun süre bloklar; genel
    # bir okuma zaman aşımı canlı aboneliği koparırdı (bkz. core/events.py).
    return redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True,
        socket_connect_timeout=3,
    )


async def ping_redis() -> bool:
    client = get_redis_client()
    try:
        return bool(await client.ping())
    finally:
        await client.aclose()
