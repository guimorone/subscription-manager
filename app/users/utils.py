from collections.abc import Callable
from http import HTTPMethod
from typing import TypedDict

import httpx2
import structlog
from pydantic import BaseModel

from utils.http import ResponseValidatorException, make_request

logger = structlog.get_logger(__name__)

VIACEP_URL = "https://viacep.com.br/ws/{cep}/json/"
CEP_DIGITS = 8
BRAZIL_CODE = "BR"


class ViaCEPResponse(TypedDict):
    cep: str
    logradouro: str
    complemento: str
    unidade: str
    bairro: str
    localidade: str
    uf: str
    estado: str
    regiao: str
    ibge: str
    gia: str
    ddd: str
    siafi: str


def _fetch_viacep_data(zip_code: str, timeout: int = 30) -> ViaCEPResponse | None:
    if not zip_code:
        return None

    digits = "".join(filter(str.isdigit, zip_code))
    if not digits or len(digits) > CEP_DIGITS:
        return None

    cep = digits.zfill(CEP_DIGITS)

    def _validate_response(response: httpx2.Response) -> None:
        if response.json().get("erro"):
            raise ResponseValidatorException(f"Address Not Found for {zip_code=}")

    try:
        response = make_request(
            method=HTTPMethod.GET,
            url=VIACEP_URL.format(cep=cep),
            timeout=timeout,
            response_validator=_validate_response,
        )
        data = response.json()

        return ViaCEPResponse(
            cep=data.get("cep", ""),
            logradouro=data.get("logradouro", ""),
            complemento=data.get("complemento", ""),
            unidade=data.get("unidade", ""),
            bairro=data.get("bairro", ""),
            localidade=data.get("localidade", ""),
            uf=data.get("uf", ""),
            estado=data.get("estado", ""),
            regiao=data.get("regiao", ""),
            ibge=data.get("ibge", ""),
            gia=data.get("gia", ""),
            ddd=data.get("ddd", ""),
            siafi=data.get("siafi", ""),
        )
    except Exception:
        logger.exception("Failed to fetch address from ViaCEP", zip_code=zip_code)
        return None


class AddressData(BaseModel):
    city: str = ""
    state: str = ""
    street: str = ""
    neighbourhood: str = ""


def _fetch_brazil_address(zip_code: str, timeout: int = 30) -> AddressData | None:
    if viacep := _fetch_viacep_data(zip_code, timeout=timeout):
        return AddressData(
            city=viacep["localidade"], state=viacep["uf"], street=viacep["logradouro"], neighbourhood=viacep["bairro"]
        )


AddressFetcher = Callable[[str, int], AddressData | None]

_ADDRESS_FETCHERS: dict[str, AddressFetcher] = {BRAZIL_CODE: _fetch_brazil_address}


def _country_code(country: object) -> str:
    code = getattr(country, "code", None)
    return str(code) if code is not None else str(country)


def fetch_address_by_zip_code(zip_code: str, country: object, timeout: int = 30) -> AddressData | None:
    if fetcher := _ADDRESS_FETCHERS.get(_country_code(country)):
        return fetcher(zip_code, timeout)

    return None
