from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict


class DayHours(BaseModel):
    open: str | None = None
    close: str | None = None
    is_closed: bool = False


class WorkingHours(BaseModel):
    monday: DayHours | None = None
    tuesday: DayHours | None = None
    wednesday: DayHours | None = None
    thursday: DayHours | None = None
    friday: DayHours | None = None
    saturday: DayHours | None = None
    sunday: DayHours | None = None


class AISettingsPlaceholder(BaseModel):
    """Bu fazda (Faz 9) KULLANILMIYOR, sadece sema iskeleti — Faz 26'da gercek
    konusma davranisina baglanacaktir (bkz. docs/company-management.md)."""

    enabled: bool = False
    greeting_message: str | None = None


class CompanySettings(BaseModel):
    working_hours: WorkingHours | None = None
    ai_settings: AISettingsPlaceholder | None = None
    contact_info: dict[str, Any] | None = None


class CompanyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    settings: dict[str, Any]
    is_active: bool


class CompanyUpdateRequest(BaseModel):
    # NOT: `slug` bilerek burada YOK — bu endpoint'ten degistirilemez
    # (bkz. docs/company-management.md "Neden slug degistirilemez").
    name: str | None = None
    settings: CompanySettings | None = None
