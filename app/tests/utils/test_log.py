from typing import Any

import pytest

from utils.log import REDACTED, is_sensitive, redact_sensitive, scrub


@pytest.mark.parametrize(
    "key",
    ["password", "api_key", "X-Api-Key", "authorization", "secret_key", "refresh_token", "private_key", "pin_code"],
)
def test_credential_keys_are_sensitive(key: str) -> None:
    assert is_sensitive(key)


@pytest.mark.parametrize("key", ["event", "client_ip", "ip_country", "user_id", "request_id", "status"])
def test_ordinary_keys_are_not_sensitive(key: str) -> None:
    assert not is_sensitive(key)


def test_sensitive_keys_are_masked() -> None:
    event = redact_sensitive(None, "info", {"password": "hunter2", "event": "login"})

    assert event["password"] == REDACTED
    assert event["event"] == "login"


def test_query_string_values_are_masked() -> None:
    event = redact_sensitive(None, "info", {"request": "GET /api/v1/user?api_key=supersecret&page=2"})

    assert "supersecret" not in event["request"]
    assert "page=2" in event["request"]


@pytest.mark.parametrize("scheme", ["Bearer", "Basic", "bearer"])
def test_authorization_schemes_are_masked(scheme: str) -> None:
    masked = scrub(f"{scheme} abc.def.ghi")

    assert "abc.def.ghi" not in masked
    assert REDACTED in masked


def test_nested_structures_are_masked() -> None:
    event = redact_sensitive(
        None,
        "info",
        {"headers": {"X-Api-Key": "zzz", "Accept": "application/json"}, "items": [{"secret_key": "s3cr3t"}]},
    )

    assert event["headers"]["X-Api-Key"] == REDACTED
    assert event["headers"]["Accept"] == "application/json"
    assert event["items"][0]["secret_key"] == REDACTED


def test_non_string_values_survive() -> None:
    event = redact_sensitive(None, "info", {"status": 200, "ok": True, "ratio": 1.5, "missing": None})

    assert event == {"status": 200, "ok": True, "ratio": 1.5, "missing": None}


def test_deeply_nested_values_stop_recursing() -> None:
    payload: Any = {"password": "leak"}
    for _ in range(12):
        payload = {"outer": payload}

    assert scrub(payload) is not None
