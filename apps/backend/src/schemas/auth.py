from __future__ import annotations

import re

from pydantic import BaseModel, EmailStr, Field, field_validator

# Sifre politikasi (AÇIK KARAR - minimal varsayilan, bkz. docs/security-and-compliance.md
# "ileri is" notu: gelismis politika - ozel karakter, sizinti kontrolu vb. - ileride eklenir).
_PASSWORD_MIN_LENGTH = 8


def _validate_password_policy(value: str) -> str:
    if len(value) < _PASSWORD_MIN_LENGTH:
        raise ValueError(f"Sifre en az {_PASSWORD_MIN_LENGTH} karakter olmalidir.")
    if not re.search(r"\d", value):
        raise ValueError("Sifre en az 1 rakam icermelidir.")
    return value


class RegisterCompanyRequest(BaseModel):
    company_name: str = Field(min_length=1)
    admin_email: EmailStr
    admin_password: str
    admin_full_name: str = Field(min_length=1)

    @field_validator("admin_password")
    @classmethod
    def _check_admin_password(cls, value: str) -> str:
        return _validate_password_policy(value)


class LoginRequest(BaseModel):
    # None ise Super Admin kapsami (ADR-015) - bkz. auth_service.login.
    company_slug: str | None = None
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _check_new_password(cls, value: str) -> str:
        return _validate_password_policy(value)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
