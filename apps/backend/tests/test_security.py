from src.core.security import hash_password, verify_password


def test_hash_password_produces_different_hash_each_time():
    # argon2id her seferinde rastgele bir salt kullanir.
    hashed1 = hash_password("sifre1234")
    hashed2 = hash_password("sifre1234")
    assert hashed1 != hashed2


def test_verify_password_succeeds_for_correct_password():
    hashed = hash_password("sifre1234")
    assert verify_password("sifre1234", hashed) is True


def test_verify_password_fails_for_wrong_password():
    hashed = hash_password("sifre1234")
    assert verify_password("yanlis-sifre1", hashed) is False


def test_hash_uses_argon2id():
    hashed = hash_password("sifre1234")
    assert hashed.startswith("$argon2id$")
