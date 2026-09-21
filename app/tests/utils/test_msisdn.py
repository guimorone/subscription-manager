import pytest

from utils.msisdn import (
    COUNTRY_RULES,
    MsisdnRules,
    canonical_msisdn,
    mask_msisdn,
    msisdn_lookup_candidates,
    pick_by_candidate_order,
)

ARGENTINA_CANONICAL = "5491126624882"

ARGENTINA_SPELLINGS = [
    "+5491126624882",
    "5491126624882",
    "541126624882",
    "5401126624882",
    "54111526624882",
    "54 9 11 2662-4882",
    "+54 (9) 11 2662 4882",
]

UNTOUCHED_NUMBERS = [
    "554198765432",
    "5511999999999",
    "12125551234",
    "447911123456",
    "4915112345678",
    "33612345678",
    "34612345678",
    "393331234567",
    "819012345678",
    "8613800138000",
    "27821234567",
    "254712345678",
    "96891234567",
]


class _Row:
    def __init__(self, msisdn: str) -> None:
        self.msisdn = msisdn


class _StubRules:
    def __init__(self, country_code: str) -> None:
        self.country_code = country_code

    def national_significant_number(self, national: str) -> str | None:
        return national or None

    def canonical(self, nsn: str) -> str:
        return f"{self.country_code}{nsn}"

    def candidates(self, nsn: str) -> list[str]:
        return [f"{self.country_code}{nsn}"]


@pytest.mark.parametrize("spelling", ARGENTINA_SPELLINGS)
def test_every_argentine_spelling_canonicalises_to_one_value(spelling: str) -> None:
    assert canonical_msisdn(spelling) == ARGENTINA_CANONICAL


@pytest.mark.parametrize("area_code_length", [2, 3, 4])
def test_carrier_prefix_is_stripped_at_each_area_code_length(area_code_length: int) -> None:
    area_code = "1" * area_code_length
    subscriber = "2" * (10 - area_code_length)

    assert canonical_msisdn(f"54{area_code}15{subscriber}") == f"549{area_code}{subscriber}"


@pytest.mark.parametrize("spelling", ARGENTINA_SPELLINGS)
def test_canonicalisation_is_idempotent(spelling: str) -> None:
    once = canonical_msisdn(spelling)

    assert canonical_msisdn(once) == once


@pytest.mark.parametrize("number", UNTOUCHED_NUMBERS)
def test_numbers_from_unregistered_countries_pass_through_as_digits(number: str) -> None:
    assert canonical_msisdn(number) == number


@pytest.mark.parametrize("number", UNTOUCHED_NUMBERS)
def test_numbers_from_unregistered_countries_never_gain_a_mobile_indicator(number: str) -> None:
    assert canonical_msisdn(number) != f"549{number[2:]}"


def test_a_rule_does_not_claim_a_number_by_shape_alone() -> None:
    assert canonical_msisdn("554198765432") == "554198765432"


@pytest.mark.parametrize("identifier", ["ENC-abc123", "token:9f8e7d", "abc123"])
def test_opaque_identifiers_pass_through_unchanged(identifier: str) -> None:
    assert canonical_msisdn(identifier) == identifier


def test_opaque_identifiers_never_yield_a_digits_only_candidate() -> None:
    candidates = msisdn_lookup_candidates("ENC-abc123")

    assert "123" not in candidates
    assert candidates == ["ENC-abc123"]


@pytest.mark.parametrize("value", ["", "   "])
def test_blank_values_have_no_candidates(value: str) -> None:
    assert msisdn_lookup_candidates(value) == []


def test_candidates_are_ordered_by_descending_confidence() -> None:
    assert msisdn_lookup_candidates("+54 11 2662-4882") == [
        "+54 11 2662-4882",
        "54 11 2662-4882",
        "541126624882",
        "+541126624882",
        "5491126624882",
        "+5491126624882",
    ]


def test_candidates_include_the_stored_canonical_form_for_every_spelling() -> None:
    for spelling in ARGENTINA_SPELLINGS:
        assert f"+{ARGENTINA_CANONICAL}" in msisdn_lookup_candidates(spelling)


def test_registry_selection_is_longest_prefix_wins() -> None:
    registry: tuple[MsisdnRules, ...] = (_StubRules("1"), _StubRules("123"))
    reversed_registry: tuple[MsisdnRules, ...] = tuple(reversed(registry))

    assert canonical_msisdn("1234567", registry) == "1234567"
    assert canonical_msisdn("1234567", registry) == canonical_msisdn("1234567", reversed_registry)


def test_argentina_is_registered_by_default() -> None:
    assert [rules.country_code for rules in COUNTRY_RULES] == ["54"]


def test_pick_by_candidate_order_prefers_the_higher_confidence_row() -> None:
    rows = [_Row("541126624882"), _Row("5491126624882")]
    candidates = ["5491126624882", "541126624882"]

    picked = pick_by_candidate_order(rows, candidates)

    assert picked is not None
    assert picked.msisdn == "5491126624882"


def test_pick_by_candidate_order_falls_back_to_the_first_row() -> None:
    rows = [_Row("5491126624882")]

    picked = pick_by_candidate_order(rows, ["999"])

    assert picked is rows[0]


def test_pick_by_candidate_order_returns_none_without_rows() -> None:
    assert pick_by_candidate_order([], ["5491126624882"]) is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [("5491126624882", "***4882"), ("4882", "***"), ("882", "***"), ("", "***")],
)
def test_mask_msisdn_keeps_only_the_trailing_digits(value: str, expected: str) -> None:
    assert mask_msisdn(value) == expected
