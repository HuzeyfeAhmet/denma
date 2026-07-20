from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.core.roles import RoleName

# Sifre politikasi Faz 7'deki ile ayni (bkz. schemas/auth.py).
_PASSWORD_MIN_LENGTH = 8


def _validate_password_policy(value: str) -> str:
    if len(value) < _PASSWORD_MIN_LENGTH:
        raise ValueError(f"Sifre en az {_PASSWORD_MIN_LENGTH} karakter olmalidir.")
    if not re.search(r"\d", value):
        raise ValueError("Sifre en az 1 rakam icermelidir.")
    return value


class EmployeeCreateRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str = Field(min_length=1)
    phone: str | None = None
    role_name: RoleName

    @field_validator("password")
    @classmethod
    def _check_password(cls, value: str) -> str:
        return _validate_password_policy(value)


class EmployeeUpdateRequest(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    role_name: RoleName | None = None
    is_active: bool | None = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID | None
    email: str
    full_name: str
    phone: str | None
    role_name: str | None
    is_active: bool
    last_login_at: datetime | None
