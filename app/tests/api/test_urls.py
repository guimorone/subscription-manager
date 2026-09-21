from http import HTTPStatus
from typing import Any

import pytest

from api.config import api

pytestmark = pytest.mark.django_db(transaction=True)


def test_the_api_is_mounted_under_v1() -> None:
    assert all(path.startswith("/api/v1/") for path in api.get_openapi_schema()["paths"])


def test_every_operation_declares_an_operation_id() -> None:
    schema = api.get_openapi_schema()
    missing = [
        f"{method.upper()} {path}"
        for path, operations in schema["paths"].items()
        for method, operation in operations.items()
        if not operation.get("operationId")
    ]

    assert missing == []


def test_the_error_envelope_is_documented() -> None:
    schema = api.get_openapi_schema()

    assert "ErrorResponse" in schema["components"]["schemas"]


def test_every_operation_documents_the_error_envelope() -> None:
    schema = api.get_openapi_schema()
    undocumented = [
        f"{method.upper()} {path}"
        for path, operations in schema["paths"].items()
        for method, operation in operations.items()
        if 401 not in {int(code) for code in operation.get("responses", {})}
    ]

    assert undocumented == []


async def test_an_unknown_path_returns_the_error_envelope(api_client: Any) -> None:
    response = await api_client.get("/api/v1/does-not-exist")

    assert response.status_code == HTTPStatus.NOT_FOUND
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["request_id"] == response.headers["X-Request-Id"]
