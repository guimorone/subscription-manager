import re
from collections.abc import Mapping
from typing import Any, Final

from structlog.typing import EventDict

REDACTED: Final[str] = "[redacted]"
MAX_DEPTH: Final[int] = 6

SENSITIVE_KEYS: Final[frozenset[str]] = frozenset(
    {
        "access_token",
        "api_key",
        "api_token",
        "app_key_secret",
        "app_security_key",
        "authorization",
        "authorization_token",
        "client_secret",
        "cookie",
        "credential",
        "credentials",
        "id_token",
        "partner_password",
        "password",
        "pin_code",
        "private_key",
        "refresh_token",
        "secret",
        "secret_key",
        "session_key",
        "set_cookie",
        "signing_key",
        "token",
        "webhook_secret",
        "x_api_key",
    }
)
SENSITIVE_FRAGMENTS: Final[tuple[str, ...]] = ("password", "secret", "token", "api_key", "private_key")

QUERY_PATTERN: Final[re.Pattern[str]] = re.compile(r"(?i)\b(" + "|".join(sorted(SENSITIVE_KEYS)) + r")=[^&\s\"']*")
SCHEME_PATTERN: Final[re.Pattern[str]] = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]+")


def is_sensitive(key: str) -> bool:
    normalized = key.lower().replace("-", "_")

    return normalized in SENSITIVE_KEYS or any(fragment in normalized for fragment in SENSITIVE_FRAGMENTS)


def scrub(value: Any, depth: int = 0) -> Any:
    """Mask credential-shaped values anywhere in a log event, including inside query strings."""
    if depth >= MAX_DEPTH:
        return value
    if isinstance(value, Mapping):
        return {key: REDACTED if is_sensitive(str(key)) else scrub(item, depth + 1) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [scrub(item, depth + 1) for item in value]
    if isinstance(value, str):
        return SCHEME_PATTERN.sub(r"\1 " + REDACTED, QUERY_PATTERN.sub(r"\1=" + REDACTED, value))

    return value


def redact_sensitive(_logger: Any, _name: str, event_dict: EventDict) -> EventDict:
    """structlog processor masking credential-shaped keys, query parameters and Authorization values."""
    return {key: REDACTED if is_sensitive(str(key)) else scrub(value) for key, value in event_dict.items()}
