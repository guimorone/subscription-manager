from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError

from users.models import UserAddress
from users.utils import BRAZIL_CODE


@pytest.mark.django_db
def test_user_address_str(user_address: UserAddress) -> None:
    user_address.street = "Main St"
    user_address.number = "123"
    user_address.neighbourhood = "Downtown"
    user_address.city = "Metropolis"
    user_address.state = "NY"
    user_address.country = "US"
    user_address.zip_code = "10001"
    user_address.save()

    assert str(user_address) == "Main St, 123, Downtown, Metropolis, NY, US, 10001"


@pytest.mark.django_db
def test_user_address_str_minimal(user_address: UserAddress) -> None:
    user_address.street = "Main St"
    user_address.number = ""
    user_address.neighbourhood = ""
    user_address.city = "Metropolis"
    user_address.state = ""
    user_address.country = "US"
    user_address.zip_code = "10001"
    user_address.save()

    assert str(user_address) == "Main St, Metropolis, US, 10001"


@pytest.mark.django_db
@patch("users.models.user_address.fetch_address_by_zip_code")
def test_clean_fetches_address_data(mock_fetch: MagicMock, user_address: UserAddress) -> None:
    mock_data = MagicMock()
    mock_data.city = "New City"
    mock_data.state = "NC"
    mock_data.street = "New Street"
    mock_data.neighbourhood = "New Hood"
    mock_fetch.return_value = mock_data

    user_address.zip_code = "12345678"
    user_address.country = BRAZIL_CODE
    user_address.clean()

    assert user_address.city == "New City"
    assert user_address.state == "NC"
    assert user_address.street == "New Street"
    assert user_address.neighbourhood == "New Hood"
    mock_fetch.assert_called_once_with("12345678", user_address.country)


@pytest.mark.django_db
@patch("users.models.user_address.fetch_address_by_zip_code")
@patch("users.models.user_address.logger")
def test_clean_logs_warning_on_fetch_failure(
    mock_logger: MagicMock, mock_fetch: MagicMock, user_address: UserAddress
) -> None:
    mock_fetch.side_effect = Exception("API Error")
    user_address.zip_code = "99999999"
    user_address.country = BRAZIL_CODE
    user_address.state = "SP"

    user_address.clean()

    mock_logger.warning.assert_called_once()
    args, kwargs = mock_logger.warning.call_args
    assert "Failed to fetch address from zip code" in args[0]
    assert kwargs["zip_code"] == "99999999"
    assert kwargs["error"] == "API Error"


@pytest.mark.django_db
@patch("users.models.user_address.fetch_address_by_zip_code")
def test_clean_validates_brazil_address_missing_state(mock_fetch: MagicMock, user_address: UserAddress) -> None:
    mock_fetch.return_value = None
    user_address.country = BRAZIL_CODE
    user_address.state = ""
    user_address.zip_code = "99999999"

    with pytest.raises(ValidationError) as exc:
        user_address.clean()

    assert "State is required for Brazil addresses." in str(exc.value)


@pytest.mark.django_db
def test_clean_skips_validation_for_non_brazil(user_address: UserAddress) -> None:
    user_address.country = "US"
    user_address.state = ""
    # Should not raise
    user_address.clean()
