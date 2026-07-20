import pytest

from src.core.exceptions import ValidationError
from src.core.phone_utils import normalize_phone_number


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("0532 123 45 67", "+905321234567"),
        ("05321234567", "+905321234567"),
        ("5321234567", "+905321234567"),
        ("+90 532 123 45 67", "+905321234567"),
        ("+905321234567", "+905321234567"),
        ("905321234567", "+905321234567"),
        ("0532-123-45-67", "+905321234567"),
        ("(0532) 123 45 67", "+905321234567"),
    ],
)
def test_normalize_phone_number_handles_various_formats(raw, expected):
    assert normalize_phone_number(raw) == expected


def test_normalize_phone_number_is_idempotent():
    once = normalize_phone_number("0532 123 45 67")
    twice = normalize_phone_number(once)
    assert once == twice == "+905321234567"


@pytest.mark.parametrize(
    "invalid",
    [
        "12345",  # cok kisa
        "053212345678901",  # cok uzun
        "abcdefghij",  # rakam yok
        "",
    ],
)
def test_normalize_phone_number_rejects_invalid_input(invalid):
    with pytest.raises(ValidationError):
        normalize_phone_number(invalid)
