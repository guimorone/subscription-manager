import pytest
from constance.test import override_config

from utils.cors import ConstanceAllowedOrigins

pytestmark = pytest.mark.django_db


@override_config(CORS_ALLOWED_ORIGINS="")
def test_empty_value_yields_no_origins() -> None:
    origins = ConstanceAllowedOrigins()
    assert len(origins) == 0
    assert list(origins) == []
    assert "https://example.com" not in origins


@override_config(CORS_ALLOWED_ORIGINS="https://a.example.com\nhttps://b.example.com")
def test_splits_on_newlines() -> None:
    origins = ConstanceAllowedOrigins()
    assert len(origins) == 2
    assert list(origins) == ["https://a.example.com", "https://b.example.com"]


@override_config(CORS_ALLOWED_ORIGINS="  https://a.example.com  \n\n\t\nhttps://b.example.com\n")
def test_strips_whitespace_and_skips_blank_lines() -> None:
    assert list(ConstanceAllowedOrigins()) == ["https://a.example.com", "https://b.example.com"]


@override_config(CORS_ALLOWED_ORIGINS="https://a.example.com/\nhttps://b.example.com///")
def test_strips_trailing_slashes() -> None:
    assert list(ConstanceAllowedOrigins()) == ["https://a.example.com", "https://b.example.com"]


@override_config(CORS_ALLOWED_ORIGINS="https://a.example.com\nhttps://b.example.com")
def test_membership_and_indexing() -> None:
    origins = ConstanceAllowedOrigins()
    assert "https://a.example.com" in origins
    assert "https://missing.example.com" not in origins
    assert origins[0] == "https://a.example.com"
    assert origins[-1] == "https://b.example.com"
    assert origins[0:1] == ["https://a.example.com"]


@override_config(CORS_ALLOWED_ORIGINS="https://a.example.com")
def test_repr_shows_resolved_origins() -> None:
    assert repr(ConstanceAllowedOrigins()) == repr(["https://a.example.com"])


def test_reflects_constance_changes_without_reinstantiating() -> None:
    origins = ConstanceAllowedOrigins()

    with override_config(CORS_ALLOWED_ORIGINS="https://first.example.com"):
        assert list(origins) == ["https://first.example.com"]

    with override_config(CORS_ALLOWED_ORIGINS="https://second.example.com"):
        assert list(origins) == ["https://second.example.com"]

    with override_config(CORS_ALLOWED_ORIGINS=""):
        assert list(origins) == []
