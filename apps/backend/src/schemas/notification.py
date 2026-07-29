from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    notification_type: str
    title: str
    message: str
    reference_type: str | None
    reference_id: uuid.UUID | None
    is_read: bool
    created_at: datetime


class UnreadCountResponse(BaseModel):
    count: int


class WsTicketResponse(BaseModel):
    # Kısa ömürlü, tek kullanımlık WebSocket bileti (bkz. docs/notification-system.md,
    # ADR "WebSocket Kimlik Doğrulama — Kısa Ömürlü Ticket Deseni").
    ticket: str
    expires_in: int
