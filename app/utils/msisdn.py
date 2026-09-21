import re
from collections.abc import Iterable, Sequence
from typing import Any, Protocol

NON_DIGITS = re.compile(r"\D")
LEADING_ZEROS = re.compile(r"^0+")
OPAQUE_IDENTIFIER = re.compile(r"[^\d\s+().-]")
MASK_VISIBLE_DIGITS = 4


class MsisdnRules(Protocol):
    country_code: str

    def national_significant_number(self, national: str) -> str | None: ...

    def canonical(self, nsn: str) -> str: ...

    def candidates(self, nsn: str) -> list[str]: ...


class HasMsisdn(Protocol):
    msisdn: Any


def digits_of(value: str) -> str:
    return NON_DIGITS.sub("", value)


def strip_trunk_prefix(digits: str) -> str:
    return LEADING_ZEROS.sub("", digits)


def _unique(values: Iterable[str]) -> list[str]:
    return [value for value in dict.fromkeys(values) if value]


AR_COUNTRY_CODE = "54"
AR_MOBILE_INDICATOR = "9"
AR_CARRIER_PREFIX = "15"
AR_NSN_LENGTH = 10
AR_AREA_CODE_LENGTHS = (2, 3, 4)


class ArgentinaMsisdnRules:
    country_code = AR_COUNTRY_CODE

    def national_significant_number(self, national: str) -> str | None:
        digits = strip_trunk_prefix(national)

        if len(digits) == AR_NSN_LENGTH:
            return digits

        if len(digits) == AR_NSN_LENGTH + 1 and digits.startswith(AR_MOBILE_INDICATOR):
            return digits[1:]

        if len(digits) == AR_NSN_LENGTH + len(AR_CARRIER_PREFIX):
            for area_code_length in AR_AREA_CODE_LENGTHS:
                carrier_prefix_end = area_code_length + len(AR_CARRIER_PREFIX)
                if digits[area_code_length:carrier_prefix_end] == AR_CARRIER_PREFIX:
                    return digits[:area_code_length] + digits[carrier_prefix_end:]

        return None

    def canonical(self, nsn: str) -> str:
        return f"{AR_COUNTRY_CODE}{AR_MOBILE_INDICATOR}{nsn}"

    def candidates(self, nsn: str) -> list[str]:
        return [f"{AR_COUNTRY_CODE}{AR_MOBILE_INDICATOR}{nsn}", f"{AR_COUNTRY_CODE}{nsn}"]


COUNTRY_RULES: tuple[MsisdnRules, ...] = (ArgentinaMsisdnRules(),)


def _resolve_country(digits: str, registry: Sequence[MsisdnRules]) -> tuple[MsisdnRules, str] | None:
    matches = sorted(
        (rules for rules in registry if digits.startswith(rules.country_code)),
        key=lambda rules: len(rules.country_code),
        reverse=True,
    )

    for rules in matches:
        if nsn := rules.national_significant_number(digits[len(rules.country_code) :]):
            return rules, nsn

    return None


def canonical_msisdn(value: str, registry: Sequence[MsisdnRules] = COUNTRY_RULES) -> str:
    """The single spelling a phone identifier is stored under. Opaque identifiers pass through unchanged."""
    trimmed = value.strip()
    if not trimmed or OPAQUE_IDENTIFIER.search(trimmed):
        return trimmed

    if not (digits := digits_of(trimmed)):
        return trimmed

    if resolved := _resolve_country(digits, registry):
        rules, nsn = resolved

        return rules.canonical(nsn)

    return digits


def msisdn_lookup_candidates(value: str, registry: Sequence[MsisdnRules] = COUNTRY_RULES) -> list[str]:
    """Every spelling a stored row could carry for this input, ordered by descending confidence."""
    trimmed = value.strip()
    if not trimmed:
        return []

    found = [trimmed, trimmed.removeprefix("+")]
    if OPAQUE_IDENTIFIER.search(trimmed):
        return _unique(found)

    if digits := digits_of(trimmed):
        found.extend((digits, f"+{digits}"))

        if (without_trunk_prefix := strip_trunk_prefix(digits)) != digits:
            found.extend((without_trunk_prefix, f"+{without_trunk_prefix}"))

        if resolved := _resolve_country(digits, registry):
            rules, nsn = resolved
            for candidate in rules.candidates(nsn):
                found.extend((candidate, f"+{candidate}"))

    return _unique(found)


def pick_by_candidate_order[RowT: HasMsisdn](rows: Sequence[RowT], candidates: Sequence[str]) -> RowT | None:
    """Resolve to one row deterministically, since the database returns an `__in` match in no defined order."""
    by_msisdn = {str(row.msisdn): row for row in rows}
    for candidate in candidates:
        if row := by_msisdn.get(candidate):
            return row

    return rows[0] if rows else None


def mask_msisdn(value: str) -> str:
    """Redact a phone identifier for logging, keeping only the trailing digits."""
    digits = digits_of(value)

    return f"***{digits[-MASK_VISIBLE_DIGITS:]}" if len(digits) > MASK_VISIBLE_DIGITS else "***"
