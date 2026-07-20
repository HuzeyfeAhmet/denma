import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from src.core.config import get_settings
from src.core.security import (
    InvalidTokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
)


def test_create_and_decode_access_token():
    user_id = uuid.uuid4()
    company_id = uuid.uuid4()
    token = create_access_token(user_id=user_id, company_id=company_id, role="firma_admini")

    payload = decode_token(token, expected_type="access")

    assert payload["sub"] == str(user_id)
    assert payload["company_id"] == str(company_id)
    assert payload["role"] == "firma_admini"
    assert payload["type"] == "access"


def test_access_token_allows_null_company_id_for_super_admin():
    user_id = uuid.uuid4()
    token = create_access_token(user_id=user_id, company_id=None, role="super_admin")

    payload = decode_token(token, expected_type="access")

    assert payload["company_id"] is None
    assert payload["role"] == "super_admin"


def test_create_and_decode_refresh_token():
    user_id = uuid.uuid4()
    token = create_refresh_token(user_id=user_id)

    payload = decode_token(token, expected_type="refresh")

    assert payload["sub"] == str(user_id)
    assert payload["type"] == "refresh"


def test_access_token_rejected_when_decoded_as_refresh():
    token = create_access_token(user_id=uuid.uuid4(), company_id=None, role="operator")
    with pytest.raises(InvalidTokenError):
        decode_token(token, expected_type="refresh")


def test_refresh_token_rejected_when_decoded_as_access():
    token = create_refresh_token(user_id=uuid.uuid4())
    with pytest.raises(InvalidTokenError):
        decode_token(token, expected_type="access")


def test_expired_access_token_is_rejected():
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expired_payload = {
        "sub": str(uuid.uuid4()),
        "company_id": None,
        "role": "operator",
        "type": "access",
        "iat": now - timedelta(minutes=30),
        "exp": now - timedelta(minutes=15),
    }
    expired_token = jwt.encode(
        expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )

    with pytest.raises(InvalidTokenError):
        decode_token(expired_token, expected_type="access")


def test_token_with_invalid_signature_is_rejected():
    token = create_access_token(user_id=uuid.uuid4(), company_id=None, role="operator")
    header, payload, signature = token.split(".")
    # Son karakteri degil ILK karakteri bozuyoruz: base64'un son karakteri bazen
    # "kullanilmayan bit" icerir ve degistirilse bile ayni baytlara decode olabilir.
    tampered_signature = ("A" if signature[0] != "A" else "B") + signature[1:]
    tampered = f"{header}.{payload}.{tampered_signature}"

    with pytest.raises(InvalidTokenError):
        decode_token(tampered, expected_type="access")
