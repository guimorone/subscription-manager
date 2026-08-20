import uuid
from datetime import datetime
from unittest.mock import patch

import jwt
import pytest
from constance.test import override_config
from django.utils import timezone

from utils.auth import (
    decode_token,
    encode_token,
    generate_access_token,
    generate_api_key,
    generate_refresh_token,
    jwt_access_token_expire_minutes,
    jwt_algorithm,
    jwt_secret_key,
)
from utils.choices import JWT_ALGORITHM_CHOICES
from utils.config import config
from utils.exceptions import JWTTokenExpired, JWTTokenIsNotValid

JWT_TEST_SECRET = "x" * 64

patch_jwt_settings = patch.multiple(
    "utils.auth",
    jwt_secret_key=lambda: JWT_TEST_SECRET,
    jwt_algorithm=lambda: "HS256",
    jwt_access_token_expire_minutes=lambda: 60,
    jwt_refresh_token_expire_minutes=lambda: 60 * 24 * 365,
)


def test_generate_api_key_returns_urlsafe_string() -> None:
    key = generate_api_key()
    assert isinstance(key, str)
    assert len(key) >= 32


def test_generate_api_key_unique() -> None:
    first, second = generate_api_key(), generate_api_key()
    assert first != second


@patch_jwt_settings
def test_encode_decode_token_roundtrip() -> None:
    payload = {"sub": "user1", "iat": 1000, "exp": 2000}
    token = encode_token(payload)
    decoded = decode_token(token, verify_exp=False)
    assert decoded["sub"] == "user1"
    assert decoded["iat"] == 1000
    assert decoded["exp"] == 2000


@patch_jwt_settings
def test_decode_token_expired_raises() -> None:
    now = timezone.now()
    payload = {"sub": "user1", "iat": int(now.timestamp()) - 100, "exp": int(now.timestamp()) - 1}
    token = jwt.encode(payload=payload, key=JWT_TEST_SECRET, algorithm="HS256")
    with pytest.raises(JWTTokenExpired):
        decode_token(token, verify_exp=True)


@patch_jwt_settings
def test_decode_token_invalid_raises() -> None:
    with pytest.raises(JWTTokenIsNotValid):
        decode_token("invalid.token.here", verify_exp=False)


@patch_jwt_settings
def test_generate_access_token_contains_sid_and_k() -> None:
    session_uuid = uuid.uuid4()
    token = generate_access_token(session_uuid, None)
    decoded = decode_token(token, verify_exp=False)
    assert decoded["sid"] == str(session_uuid)
    assert decoded["k"] == "a"
    assert decoded["sst"] == 0
    assert decoded["sexp"] == 0


@patch_jwt_settings
def test_generate_access_token_with_subscription_expiration() -> None:
    session_uuid = uuid.uuid4()
    exp_date = datetime(2030, 1, 1, tzinfo=timezone.get_current_timezone())
    token = generate_access_token(session_uuid, exp_date)
    decoded = decode_token(token, verify_exp=False)
    assert decoded["sid"] == str(session_uuid)
    assert decoded["k"] == "a"
    assert decoded["sst"] == 1
    assert decoded["sexp"] == int(exp_date.timestamp())


@patch_jwt_settings
def test_generate_refresh_token_contains_sid_and_k() -> None:
    session_uuid = uuid.uuid4()
    token = generate_refresh_token(session_uuid)
    decoded = decode_token(token, verify_exp=False)
    assert decoded["sid"] == str(session_uuid)
    assert decoded["k"] == "r"


@pytest.mark.django_db
@override_config(JWT_SECRET_KEY="", JWT_ALGORITHM="", JWT_ACCESS_TOKEN_EXPIRE_MINUTES=None)
def test_jwt_settings_fall_back_to_env_when_constance_blank() -> None:
    assert jwt_secret_key() == config.jwt.secret_key
    assert jwt_algorithm() == config.jwt.algorithm
    assert jwt_access_token_expire_minutes() == config.jwt.access_token_expire_minutes


@pytest.mark.django_db
@override_config(JWT_SECRET_KEY=JWT_TEST_SECRET, JWT_ALGORITHM="HS512", JWT_ACCESS_TOKEN_EXPIRE_MINUTES=42)
def test_jwt_settings_prefer_constance_when_set() -> None:
    assert jwt_secret_key() == JWT_TEST_SECRET
    assert jwt_algorithm() == "HS512"
    assert jwt_access_token_expire_minutes() == 42


def test_jwt_algorithm_choices_are_hmac_only() -> None:
    values = [value for value, _label in JWT_ALGORITHM_CHOICES if value]

    assert values == ["HS256", "HS384", "HS512"]


@pytest.mark.parametrize("algorithm", ["HS256", "HS384", "HS512"])
def test_every_offered_algorithm_can_sign_and_verify(algorithm: str) -> None:
    with patch.multiple("utils.auth", jwt_secret_key=lambda: JWT_TEST_SECRET, jwt_algorithm=lambda: algorithm):
        token = encode_token({"sub": "user1"})

        assert decode_token(token, verify_exp=False)["sub"] == "user1"
