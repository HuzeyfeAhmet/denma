import pytest
from pydantic import ValidationError as PydanticValidationError

from src.schemas.company import AISettingsPlaceholder, CompanySettings, DayHours, WorkingHours


def test_day_hours_defaults():
    day = DayHours()
    assert day.open is None
    assert day.close is None
    assert day.is_closed is False


def test_working_hours_accepts_partial_days():
    hours = WorkingHours(monday=DayHours(open="08:00", close="18:00"))
    assert hours.monday.open == "08:00"
    assert hours.tuesday is None


def test_ai_settings_placeholder_defaults_to_disabled():
    settings = AISettingsPlaceholder()
    assert settings.enabled is False
    assert settings.greeting_message is None


def test_company_settings_full_roundtrip():
    settings = CompanySettings(
        working_hours=WorkingHours(monday=DayHours(open="09:00", close="17:00")),
        ai_settings=AISettingsPlaceholder(enabled=False),
        contact_info={"phone": "+90 555 000 00 00"},
    )
    dumped = settings.model_dump()
    assert dumped["working_hours"]["monday"]["open"] == "09:00"
    assert dumped["ai_settings"]["enabled"] is False
    assert dumped["contact_info"]["phone"] == "+90 555 000 00 00"


def test_company_settings_all_fields_optional():
    settings = CompanySettings()
    assert settings.working_hours is None
    assert settings.ai_settings is None
    assert settings.contact_info is None


def test_day_hours_rejects_wrong_type():
    with pytest.raises(PydanticValidationError):
        DayHours(is_closed="not-a-bool-and-not-parseable")
