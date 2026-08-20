from collections.abc import Callable

import pytest
from django.core.exceptions import ValidationError

from utils import validators as v


@pytest.mark.parametrize(
    ("validator", "valid_value"),
    [
        (v.validate_br_cpf, "11144477735"),
        (v.validate_br_cnpj, "11222333000181"),
    ],
)
def test_validator_accepts_valid(validator: Callable[[str], None], valid_value: str) -> None:
    validator(valid_value)


@pytest.mark.parametrize(
    ("validator", "invalid_value"),
    [
        (v.validate_br_cpf, "00000000000"),
        (v.validate_br_cnpj, "00000000000000"),
        (v.validate_br_cpf, "short"),
        (v.validate_br_cnpj, "x"),
    ],
)
def test_validator_raises_on_invalid(validator: Callable[[str], None], invalid_value: str) -> None:
    with pytest.raises(ValidationError):
        validator(invalid_value)
