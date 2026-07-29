"""WebSocket katmanı (Faz 22): kısa ömürlü ticket endpoint'i + canlı bildirim
soketi. Güvenlik gerekçesi: docs/notification-system.md Bölüm 8, ADR-038."""

from __future__ import annotations

import asyncio
import contextlib
import uuid

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.core.events import subscribe_events
from src.core.ws_ticket import consume_ticket, issue_ticket
from src.models.user import User
from src.schemas.notification import WsTicketResponse

router = APIRouter(tags=["notifications-ws"])

# Ticket geçersiz/tüketilmiş/süresi dolmuş → uygulama-tanımlı WS kapatma kodu.
_WS_CLOSE_UNAUTHORIZED = 4401


@router.post("/ws-ticket", response_model=WsTicketResponse)
async def create_ws_ticket(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mevcut (httpOnly cookie ile doğrulanmış, BFF üzerinden gelen) kimliğe
    bağlı kısa ömürlü WS bileti üretir. JWT tarayıcıya gitmez (ADR-030/038)."""
    role_name = current_user.role.name if current_user.role else None
    ticket = await issue_ticket(current_user.id, current_user.company_id, role_name)
    return WsTicketResponse(ticket=ticket, expires_in=60)


@router.websocket("/ws/notifications")
async def notifications_ws(websocket: WebSocket) -> None:
    ticket = websocket.query_params.get("ticket")
    identity = await consume_ticket(ticket or "")
    if identity is None:
        # Handshake'i reddet (accept edilmeden kapat) — geçersiz/tüketilmiş bilet.
        await websocket.close(code=_WS_CLOSE_UNAUTHORIZED)
        return

    await websocket.accept()
    user_id = identity["user_id"]
    role = identity["role"]
    company_id = uuid.UUID(str(identity["company_id"]))

    async def _forward() -> None:
        # Firma kanalını dinle; yalnız BU kullanıcıya (doğrudan ya da rolü
        # üzerinden) hedeflenen bildirimleri ilet — aynı firmadaki başka bir
        # kullanıcının kişisel bildirimi bu sokete gitmez.
        async for event in subscribe_events(company_id):
            if event.get("event_type") != "notification_created":
                continue
            payload = event.get("payload", {})
            if payload.get("recipient_user_id") == user_id or payload.get("recipient_role") == role:
                await websocket.send_json(payload)

    forward_task = asyncio.create_task(_forward())
    try:
        # İstemciden mesaj beklemiyoruz; bu döngü yalnız bağlantı kopuşunu
        # (WebSocketDisconnect) algılamak için var.
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        forward_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await forward_task
