from datetime import date
from unittest.mock import patch

import pytest

from utils.dates import calculate_age


@pytest.mark.parametrize(
    ("birthday", "today", "expected"),
    [
        (date(2000, 1, 1), date(2010, 1, 1), 10),
        (date(2000, 1, 1), date(2010, 12, 31), 10),
        (date(2000, 6, 15), date(2010, 6, 14), 9),
        (date(2000, 6, 15), date(2010, 6, 15), 10),
        (date(2000, 6, 15), date(2010, 6, 16), 10),
        (date(1990, 12, 31), date(2000, 1, 1), 9),
    ],
)
def test_calculate_age(birthday: date, today: date, expected: int) -> None:
    with patch("utils.dates.date") as mock_date:
        mock_date.today.return_value = today
        assert calculate_age(birthday) == expected
