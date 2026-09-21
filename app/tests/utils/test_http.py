from http import HTTPMethod
from typing import Any
from unittest.mock import MagicMock, patch

import httpx2
import pytest

from utils.http import ResponseValidatorException, make_request


@patch("utils.http.httpx2.Client")
def test_make_request_success(mock_client_class: Any) -> None:
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_client = MagicMock()
    mock_client.request.return_value = mock_response
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = None
    mock_client_class.return_value = mock_client
    result = make_request(HTTPMethod.GET, "https://example.com")
    assert result is mock_response
    mock_response.raise_for_status.assert_called_once()


@patch("utils.http.httpx2.Client")
def test_make_request_calls_response_validator(mock_client_class: Any) -> None:
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_client = MagicMock()
    mock_client.request.return_value = mock_response
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = None
    mock_client_class.return_value = mock_client
    validator = MagicMock()
    make_request(HTTPMethod.GET, "https://example.com", response_validator=validator)
    validator.assert_called_once_with(mock_response)


@patch("utils.http.httpx2.Client")
def test_make_request_validator_raises_retries(mock_client_class: Any) -> None:
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_client = MagicMock()
    mock_client.request.return_value = mock_response
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = None
    mock_client_class.return_value = mock_client
    validator = MagicMock(side_effect=ResponseValidatorException("invalid"))
    with pytest.raises(ResponseValidatorException):
        make_request(HTTPMethod.GET, "https://example.com", response_validator=validator)
    assert validator.call_count == 3


@patch("utils.http.httpx2.Client")
def test_make_request_http_status_error_retries(mock_client_class: Any) -> None:
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock(
        side_effect=httpx2.HTTPStatusError("err", request=MagicMock(), response=MagicMock())
    )
    mock_client = MagicMock()
    mock_client.request.return_value = mock_response
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = None
    mock_client_class.return_value = mock_client
    with pytest.raises(httpx2.HTTPStatusError):
        make_request(HTTPMethod.GET, "https://example.com")
    assert mock_response.raise_for_status.call_count == 3
