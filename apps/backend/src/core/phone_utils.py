import re

from src.core.exceptions import ValidationError

# Bu modul, telefon numarasi normalizasyonu icin MERKEZI kaynaktir. Faz 10'da
# CRM (services/customer_service.py) tarafindan kullanilir; Faz 23+'ta AI
# telefon entegrasyonu da AYNI fonksiyonu kullanacak — boylece "AI'in aradigi
# numara" ile "CRM'de kayitli numara" farkli normalizasyon mantiklari yuzunden
# eslesmez hale gelmez (bkz. docs/customer-management.md).

_TURKEY_COUNTRY_CODE = "90"
_NATIONAL_NUMBER_LENGTH = 10


def normalize_phone_number(raw: str) -> str:
    """Turkce telefon numaralarini '+90XXXXXXXXXX' formatina normalize eder.

    Ornekler:
        '0532 123 45 67'    -> '+905321234567'
        '5321234567'        -> '+905321234567'
        '+90 532 123 45 67' -> '+905321234567'
        '905321234567'      -> '+905321234567'

    Bosluk/tire/parantez gibi ayiricilar temizlenir; sonuc her zaman ayni
    kanonik formatta olur, boylece ayni numara farkli formatlarda iki kez
    kayitli gorunmez ve arama (GET /customers/search) guvenilir olur.
    """
    digits = re.sub(r"\D", "", raw)

    if digits.startswith(_TURKEY_COUNTRY_CODE) and len(digits) == len(_TURKEY_COUNTRY_CODE) + _NATIONAL_NUMBER_LENGTH:
        national = digits[len(_TURKEY_COUNTRY_CODE) :]
    elif digits.startswith("0") and len(digits) == _NATIONAL_NUMBER_LENGTH + 1:
        national = digits[1:]
    elif len(digits) == _NATIONAL_NUMBER_LENGTH:
        national = digits
    else:
        raise ValidationError(f"Gecersiz telefon numarasi: '{raw}'")

    return f"+{_TURKEY_COUNTRY_CODE}{national}"
