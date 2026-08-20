import uuid
from unittest.mock import patch

from utils.misc import (
    generate_friendly_coupon_code,
    generate_unique_friendly_coupon_code,
    generate_unique_string,
)


def test_generate_unique_string_is_uuid() -> None:
    s = generate_unique_string()
    uuid.UUID(s)


def test_generate_unique_string_unique() -> None:
    assert generate_unique_string() != generate_unique_string()


def test_generate_friendly_coupon_code_format() -> None:
    code = generate_friendly_coupon_code()
    parts = code.split("-")
    assert len(parts) == 3
    assert all(len(p) == 3 for p in parts)
    assert all(c.isalnum() for c in code.replace("-", ""))


def test_generate_unique_friendly_coupon_code_returns_when_not_exists() -> None:
    with patch("utils.misc.generate_friendly_coupon_code", side_effect=["ABC-DEF-GHI"]):
        result = generate_unique_friendly_coupon_code(exists=lambda c: False)
    assert result == "ABC-DEF-GHI"


def test_generate_unique_friendly_coupon_code_retries_until_unique() -> None:
    with patch(
        "utils.misc.generate_friendly_coupon_code",
        side_effect=["ABC-DEF-GHI", "ABC-DEF-GHI", "XYZ-123-456"],
    ):
        result = generate_unique_friendly_coupon_code(exists=lambda c: c == "ABC-DEF-GHI")
    assert result == "XYZ-123-456"
