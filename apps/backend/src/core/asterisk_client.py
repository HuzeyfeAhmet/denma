"""Asterisk ARI (Asterisk REST Interface) istemcisi — ince katman (Faz 23).

Bu faz yalnız İSKELET kurar: ARI'ye bağlanır, temel çağrı olaylarını
(`StasisStart` vb.) dinler ve LOGLAR. Henüz `Call`/`CallLog` modeli veya
`publish_event()` entegrasyonu YOKTUR — o Faz 24'te eklenecek (bkz.
docs/telephony-architecture.md, Bölüm "Faz 24-26 nereye bağlanır").

İki bağlantı yolu (ARI standardı):
- REST (HTTP, httpx): kontrol/health, örn. GET /ari/asterisk/info.
- Events (WebSocket): Asterisk, Stasis uygulamasına giren çağrılar için olayları
  buradan iter. URL: ws://<host>/ari/events?api_key=user:pass&app=<ari_app>.

Kimlik bilgileri .env'den gelir (config.Settings.ari_*); asla koda yazılmaz.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

import httpx
import structlog
import websockets

from src.core.config import Settings, get_settings

logger = structlog.get_logger(__name__)


def _rest_base(settings: Settings) -> str:
    # ari_base_url örn. "http://asterisk:8088" → REST kökü "<base>/ari".
    return f"{settings.ari_base_url.rstrip('/')}/ari"


def build_events_ws_url(settings: Settings) -> str:
    """ARI olay WebSocket URL'ini üretir. http→ws, https→wss'e çevrilir; api_key
    (user:pass) ve app query olarak eklenir. Parola URL-encode edilir."""
    parts = urlsplit(settings.ari_base_url)
    scheme = "wss" if parts.scheme == "https" else "ws"
    api_key = f"{settings.ari_user}:{settings.ari_password}"
    query = f"api_key={quote(api_key, safe='')}&app={quote(settings.ari_app, safe='')}"
    return urlunsplit((scheme, parts.netloc, "/ari/events", query, ""))


async def check_ari_health(settings: Settings | None = None, *, timeout: float = 5.0) -> bool:
    """ARI'nin ayakta ve kimlik doğrulamanın geçerli olduğunu doğrular
    (GET /ari/asterisk/info). Bağlanılamaz/401 ise False döner — çağıran
    (healthcheck/test) buna göre davranır."""
    settings = settings or get_settings()
    url = f"{_rest_base(settings)}/asterisk/info"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(url, auth=(settings.ari_user, settings.ari_password))
        return resp.status_code == 200
    except httpx.HTTPError:
        return False


async def listen_events(settings: Settings | None = None) -> AsyncIterator[dict[str, Any]]:
    """ARI olay WebSocket'ine bağlanır ve gelen her olayı çözümlenmiş dict olarak
    yield eder. Faz 23'te çağıran yalnız loglar; Faz 24'te bunlar
    `publish_event()` ile event bus'a taşınacak (Faz 22 deseni)."""
    settings = settings or get_settings()
    url = build_events_ws_url(settings)
    async with websockets.connect(url) as ws:
        logger.info("ari_connected", app=settings.ari_app)
        async for raw in ws:
            try:
                event = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("ari_event_parse_failed")
                continue
            yield event


async def run_event_logger(settings: Settings | None = None) -> None:
    """İskelet dinleyici (Faz 23): olayları yalnız LOGLAR. StasisStart bir
    çağrının Stasis uygulamamıza girdiğini gösterir; StasisEnd çıkışını.
    Faz 24'te burası `publish_event("call_...", ...)` çağıracak."""
    async for event in listen_events(settings):
        event_type = event.get("type", "unknown")
        if event_type == "StasisStart":
            channel = event.get("channel", {})
            logger.info(
                "call_started",
                channel_id=channel.get("id"),
                caller=channel.get("caller", {}).get("number"),
            )
        elif event_type == "StasisEnd":
            logger.info("call_ended", channel_id=event.get("channel", {}).get("id"))
        else:
            logger.debug("ari_event", event_type=event_type)
