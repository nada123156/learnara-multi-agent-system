import jwt
import pytest

from app.core import security
from app.core.config import get_settings


def test_password_hash_roundtrip_and_salt():
    h1 = security.hash_password("Passw0rd123")
    h2 = security.hash_password("Passw0rd123")
    assert h1 != h2  # random salt
    assert security.verify_password("Passw0rd123", h1)
    assert not security.verify_password("wrong-password1", h1)


@pytest.mark.parametrize("stored", ["", "garbage", "scrypt$x$y", "bcrypt$1$2$3$4$5"])
def test_verify_password_rejects_malformed_hashes(stored):
    assert security.verify_password("anything1", stored) is False


def test_password_policy():
    assert security.password_policy_errors("abcdefg1") == []
    assert security.password_policy_errors("short1")
    assert security.password_policy_errors("onlyletters")
    assert security.password_policy_errors("12345678")
    assert security.password_policy_errors("a1" * 70)  # too long


def test_temporary_passwords_always_valid():
    for _ in range(30):
        assert security.password_policy_errors(security.generate_temporary_password()) == []


def test_access_token_roundtrip():
    token = security.create_access_token(user_id=7, role="teacher", token_version=3)
    payload = security.decode_access_token(token)
    assert payload["sub"] == "7" and payload["role"] == "teacher" and payload["tv"] == 3


def test_tampered_token_rejected():
    token = security.create_access_token(user_id=1, role="admin", token_version=0)
    with pytest.raises(jwt.InvalidTokenError):
        security.decode_access_token(token[:-3] + "abc")


def test_expired_token_rejected():
    s = get_settings()
    token = jwt.encode({"sub": "1", "iat": 1, "exp": 2, "type": "access"}, s.jwt_secret_key, algorithm=s.jwt_algorithm)
    with pytest.raises(jwt.ExpiredSignatureError):
        security.decode_access_token(token)


def test_wrong_token_type_rejected():
    s = get_settings()
    token = jwt.encode(
        {"sub": "1", "iat": 1, "exp": 9999999999, "type": "refresh"}, s.jwt_secret_key, algorithm=s.jwt_algorithm
    )
    with pytest.raises(jwt.InvalidTokenError):
        security.decode_access_token(token)


def test_alg_none_rejected():
    token = jwt.encode({"sub": "1", "iat": 1, "exp": 9999999999, "type": "access"}, "", algorithm="none")
    with pytest.raises(jwt.InvalidTokenError):
        security.decode_access_token(token)
