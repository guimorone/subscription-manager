from unittest.mock import mock_open, patch

import pytest

from utils.config import Environment, get_app_version


def test_get_app_version_reads_pyproject() -> None:
    with patch("builtins.open", mock_open(read_data=b'[project]\nversion = "1.2.3"')):
        assert get_app_version() == "1.2.3"


@pytest.mark.parametrize(
    ("env", "is_local", "is_staging", "is_production"),
    [
        (Environment.LOCAL, True, False, False),
        (Environment.STAGING, False, True, False),
        (Environment.PRODUCTION, False, False, True),
    ],
)
def test_environment_properties(env: Environment, is_local: bool, is_staging: bool, is_production: bool) -> None:
    assert env.is_local is is_local
    assert env.is_staging is is_staging
    assert env.is_production is is_production
