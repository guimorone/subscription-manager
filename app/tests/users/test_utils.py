from typing import Any
from unittest.mock import MagicMock, patch

from users.utils import fetch_address_by_zip_code


def test_fetch_address_by_zip_code_non_brazil_returns_none() -> None:
    result = fetch_address_by_zip_code("12345", "US")
    assert result is None


@patch("users.utils.make_request")
def test_fetch_address_by_zip_code_brazil_success(mock_make_request: Any) -> None:
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "cep": "01310100",
        "logradouro": "Av Paulista",
        "localidade": "São Paulo",
        "uf": "SP",
        "bairro": "Bela Vista",
    }
    mock_make_request.return_value = mock_response
    result = fetch_address_by_zip_code("01310100", "BR")
    assert result is not None
    assert result.city == "São Paulo"
    assert result.state == "SP"
    assert result.street == "Av Paulista"
    assert result.neighbourhood == "Bela Vista"


@patch("users.utils.make_request")
def test_fetch_address_by_zip_code_brazil_erro_returns_none(mock_make_request: Any) -> None:
    mock_response = MagicMock()
    mock_response.json.return_value = {"erro": True}

    def side_effect(*args, **kwargs):
        if validator := kwargs.get("response_validator"):
            validator(mock_response)

    mock_make_request.side_effect = side_effect
    result = fetch_address_by_zip_code("00000000", "BR")
    assert result is None


def test_fetch_address_by_zip_code_empty_zip_returns_none() -> None:
    result = fetch_address_by_zip_code("", "BR")
    assert result is None
