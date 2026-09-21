from http import HTTPStatus
from typing import Any

import pytest

pytestmark = pytest.mark.django_db(transaction=True)

LOGIN_URL = "/api/v1/sessions/login"
ANONYMOUS_URL = "/api/v1/sessions/anonymous"
REFRESH_URL = "/api/v1/sessions/refresh"
LOGOUT_URL = "/api/v1/sessions/logout"
EXCHANGE_URL = "/api/v1/sessions/login/device-code/exchange"


async def test_login_returns_a_token_pair(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    response = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]


async def test_a_wrong_password_and_an_unknown_email_fail_identically(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    wrong_password = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "nope"}, content_type="application/json"
    )
    unknown_email = await api_client.post(
        LOGIN_URL, {"email": "nobody@example.com", "password": "nope"}, content_type="application/json"
    )

    assert wrong_password.status_code == unknown_email.status_code == HTTPStatus.UNAUTHORIZED
    assert wrong_password.json()["error"]["code"] == unknown_email.json()["error"]["code"]
    assert wrong_password.json()["error"]["reason"] == unknown_email.json()["error"]["reason"]
    assert wrong_password.json()["error"]["message"] == unknown_email.json()["error"]["message"]


async def test_login_rejects_a_malformed_email(api_client: Any) -> None:
    response = await api_client.post(
        LOGIN_URL, {"email": "not-an-email", "password": "x"}, content_type="application/json"
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert any("email" in issue["field"] for issue in body["error"]["issues"])


async def test_an_anonymous_session_is_created(api_client: Any, patch_constance_limits: Any) -> None:
    response = await api_client.post(ANONYMOUS_URL, {}, content_type="application/json")

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["access_token"]


async def test_a_refresh_token_rotates_the_pair(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )
    refresh_token = login.json()["refresh_token"]

    response = await api_client.post(REFRESH_URL, {"refresh_token": refresh_token}, content_type="application/json")

    assert response.status_code == HTTPStatus.OK
    assert response.json()["access_token"]


async def test_refreshing_with_an_access_token_is_rejected(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    response = await api_client.post(
        REFRESH_URL, {"refresh_token": login.json()["access_token"]}, content_type="application/json"
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_logout_succeeds_even_for_an_unusable_token(api_client: Any) -> None:
    response = await api_client.post(LOGOUT_URL, {"refresh_token": "garbage"}, content_type="application/json")

    assert response.status_code == HTTPStatus.NO_CONTENT


async def test_a_missing_and_a_wrong_api_key_are_indistinguishable(api_client: Any, partner_vizio: Any) -> None:
    payload = {"device_code": "0f7d0f66-6d0f-4f3a-9f3a-6d0f4f3a9f3a"}
    missing = await api_client.post(EXCHANGE_URL, payload, content_type="application/json")
    wrong = await api_client.post(
        EXCHANGE_URL, payload, content_type="application/json", headers={"x-api-key": "not-a-real-key"}
    )

    assert missing.status_code == wrong.status_code == HTTPStatus.UNAUTHORIZED
    assert missing.json()["error"] | {"request_id": ""} == wrong.json()["error"] | {"request_id": ""}


async def test_a_valid_partner_key_passes_authentication(api_client: Any, partner_vizio: Any) -> None:
    response = await api_client.post(
        EXCHANGE_URL,
        {"device_code": "0f7d0f66-6d0f-4f3a-9f3a-6d0f4f3a9f3a"},
        content_type="application/json",
        headers={"x-api-key": partner_vizio.api_key},
    )

    assert response.status_code == HTTPStatus.NOT_FOUND


async def test_a_deactivated_partner_key_is_rejected(api_client: Any, partner_vizio: Any) -> None:
    partner_vizio.is_active = False
    await partner_vizio.asave()

    response = await api_client.post(
        EXCHANGE_URL,
        {"device_code": "0f7d0f66-6d0f-4f3a-9f3a-6d0f4f3a9f3a"},
        content_type="application/json",
        headers={"x-api-key": partner_vizio.api_key},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_the_request_id_is_echoed(api_client: Any) -> None:
    response = await api_client.post(EXCHANGE_URL, {}, content_type="application/json")

    assert response.headers["X-Request-Id"]
    assert response.json()["error"]["request_id"] == response.headers["X-Request-Id"]
