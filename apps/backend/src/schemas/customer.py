from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CustomerCreateRequest(BaseModel):
    full_name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    address: str | None = None
    neighborhood: str | None = None
    notes: str | None = None


class CustomerUpdateRequest(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    address: str | None = None
    neighborhood: str | None = None
    notes: str | None = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    full_name: str
    phone: str
    address: str | None
    neighborhood: str | None
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
