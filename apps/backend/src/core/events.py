"""Redis pub/sub tabanlı event bus (Faz 22).

Tasarım prensibi: event bus KİM DİNLİYOR bilmez, sadece yayınlar. Bir servis
(örn. order_service) bir olay yayınlar; kimin dinlediğiyle ilgilenmez. Bildirim
oluşturma/kalıcılaştırma mantığı (`notification_service`) ve gerçek zamanlı
teslim (WebSocket handler) ayrı katmanlardır.

Akış (bkz. docs/notification-system.md):
  Servis → notification_service.create_notification()
         → DB'ye yazar (transactional)
         → publish_event("notification_created", ...) → Redis
  WebSocket handler → subscribe_events(company_id) → Redis'ten dinler
         → hedefe uygun bildirimi bağlı istemciye canlı iletir → Frontend

Genişletilebilirlik: Faz 23+ AI telefon sistemi de aynı `publish_event()`'i
kullanarak (örn. "call_incoming") bu altyapıya olay basabilir — bu fazda AI'a
özel hiçbir şey kurulmadı.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from src.core.redis import get_redis_client


def company_channel(company_id: uuid.UUID) -> str:
    """Bir firmanın olay kanalı. Kanal firma-bazlıdır → multi-tenant izolasyon
    pub/sub katmanında da korunur (bir firmanın dinleyicisi başka firmanın
    kanalını görmez)."""
    return f"company:{company_id}:events"


async def publish_event(event_type: str, company_id: uuid.UUID, payload: dict[str, Any]) -> None:
    """`company:{company_id}:events` kanalına JSON bir olay yayınlar. Dinleyici
    olmasa bile hatasız döner (Redis PUBLISH, abonesi olmayan kanalda 0 döner)."""
    client = get_redis_client()
    try:
        message = json.dumps(
            {"event_type": event_type, "company_id": str(company_id), "payload": payload}
        )
        await client.publish(company_channel(company_id), message)
    finally:
        await client.aclose()


async def subscribe_events(company_id: uuid.UUID) -> AsyncIterator[dict[str, Any]]:
    """O firmanın kanalını dinleyen async generator. Her gerçek mesaj için
    çözümlenmiş olay sözlüğünü (`{"event_type", "company_id", "payload"}`) yield
    eder. WebSocket handler bunu tüketir; iptal edildiğinde (bağlantı kapanınca)
    finally bloğu aboneliği ve bağlantıyı temizler."""
    client = get_redis_client()
    pubsub = client.pubsub()
    channel = company_channel(company_id)
    await pubsub.subscribe(channel)
    try:
        async for message in pubsub.listen():
            if message.get("type") != "message":
                continue  # subscribe/unsubscribe onay mesajlarını atla
            data = message.get("data")
            if data is None:
                continue
            yield json.loads(data)
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
        await client.aclose()
