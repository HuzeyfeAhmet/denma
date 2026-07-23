from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID | None
    email: str
    full_name: str
    phone: str | None
    is_active: bool
    last_login_at: datetime | None
    # Rol adı (orn. "teslimatci", "firma_admini"). Frontend rol-bazlı
    # yönlendirme için kullanır (Faz 20) — güvenlik değil, UX (bkz.
    # docs/mobile-delivery-screen.md).
    role: str | None = None

    @field_validator("role", mode="before")
    @classmethod
    def _role_to_name(cls, value: object) -> str | None:
        # from_attributes ile ORM'den `user.role` (Role nesnesi) gelir; adına
        # indirger. Zaten string/None ise oldugu gibi birakir. Boylece hem
        # get_me (ORM) hem GET /users (ORM listesi) dogru serialize olur.
        if value is None or isinstance(value, str):
            return value
        return getattr(value, "name", None)
