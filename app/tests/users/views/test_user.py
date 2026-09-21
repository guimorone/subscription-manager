from http import HTTPStatus
from typing import Any

import pytest

from users.models import User

pytestmark = pytest.mark.django_db(transaction=True)

USER_URL = "/api/v1/user"
LOGIN_URL = "/api/v1/sessions/login"
PHONE_URL = "/api/v1/user/phone"

REGISTRATION = {
    "email": "new@example.com",
    "password": "NewPass!12345",
    "first_name": "New",
    "last_name": "Person",
}


async def _bearer(api_client: Any, email: str, password: str) -> dict[str, str]:
    login = await api_client.post(LOGIN_URL, {"email": email, "password": password}, content_type="application/json")

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_registration_returns_the_user_and_a_token_pair(api_client: Any, patch_constance_limits: Any) -> None:
    response = await api_client.post(USER_URL, REGISTRATION, content_type="application/json")

    assert response.status_code == HTTPStatus.CREATED
    body = response.json()
    assert body["user"]["email"] == REGISTRATION["email"]
    assert body["user"]["is_anonymous"] is False
    assert body["access_token"] and body["refresh_token"]


async def test_registration_rejects_a_duplicate_email(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    response = await api_client.post(USER_URL, {**REGISTRATION, "email": user.email}, content_type="application/json")

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["error"]["code"] == "conflict"


async def test_registration_rejects_a_short_password(api_client: Any) -> None:
    response = await api_client.post(USER_URL, {**REGISTRATION, "password": "short"}, content_type="application/json")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


async def test_reading_the_account_requires_a_bearer(api_client: Any) -> None:
    response = await api_client.get(USER_URL)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_the_signed_in_account_can_be_read_and_updated(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user.email, "testpass123")

    read = await api_client.get(USER_URL, headers=headers)
    assert read.status_code == HTTPStatus.OK
    assert read.json()["id"] == user.id

    updated = await api_client.patch(
        USER_URL, {"first_name": "Renamed"}, content_type="application/json", headers=headers
    )
    assert updated.status_code == HTTPStatus.OK
    assert updated.json()["first_name"] == "Renamed"


async def test_closing_the_account_deactivates_it_and_revokes_the_token(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user.email, "testpass123")

    closed = await api_client.delete(USER_URL, headers=headers)
    assert closed.status_code == HTTPStatus.NO_CONTENT

    await user.arefresh_from_db()
    assert user.is_active is False

    after = await api_client.get(USER_URL, headers=headers)
    assert after.status_code == HTTPStatus.UNAUTHORIZED


async def test_changing_the_password_revokes_existing_sessions(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user.email, "testpass123")

    response = await api_client.patch(
        "/api/v1/user/change-password",
        {"old_password": "testpass123", "new_password": "BrandNew!123"},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert (await api_client.get(USER_URL, headers=headers)).status_code == HTTPStatus.UNAUTHORIZED


async def test_changing_the_password_rejects_a_wrong_current_password(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user.email, "testpass123")

    response = await api_client.patch(
        "/api/v1/user/change-password",
        {"old_password": "not-it", "new_password": "BrandNew!123"},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["error"]["reason"] == "invalid_credentials"


async def test_check_email_reports_availability(api_client: Any, user: Any) -> None:
    taken = await api_client.get(f"{USER_URL}/check-email", {"email": user.email})
    free = await api_client.get(f"{USER_URL}/check-email", {"email": "free@example.com"})

    assert taken.json()["available"] is False
    assert free.json()["available"] is True


async def test_check_document_reports_availability(api_client: Any, user_identity_document: Any) -> None:
    response = await api_client.get(
        f"{USER_URL}/check-document",
        {"kind": user_identity_document.kind, "identity_code": "11144477735"},
    )

    assert response.json()["available"] is False


async def test_requesting_a_reset_is_accepted_for_an_unknown_address(api_client: Any) -> None:
    known = await api_client.post(
        f"{USER_URL}/reset-password", {"email": "nobody@example.com"}, content_type="application/json"
    )

    assert known.status_code == HTTPStatus.ACCEPTED
    assert known.json()["accepted"] is True


async def test_a_reset_token_round_trips(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    from users.service import UserService

    token = await UserService.make_password_reset_token(user)

    response = await api_client.post(
        f"{USER_URL}/reset-password/confirm",
        {"email": user.email, "token": token, "new_password": "AfterReset!123"},
        content_type="application/json",
    )

    assert response.status_code == HTTPStatus.NO_CONTENT
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "AfterReset!123"}, content_type="application/json"
    )
    assert login.status_code == HTTPStatus.OK


async def test_a_tampered_reset_token_is_rejected(api_client: Any, user: Any) -> None:
    response = await api_client.post(
        f"{USER_URL}/reset-password/confirm",
        {"email": user.email, "token": "not-a-real-token", "new_password": "AfterReset!123"},
        content_type="application/json",
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_registering_a_phone_identifier_is_idempotent_across_spellings(api_client: Any) -> None:
    first = await api_client.post(PHONE_URL, {"msisdn": "+5491126624882"}, content_type="application/json")
    second = await api_client.post(PHONE_URL, {"msisdn": "5401126624882"}, content_type="application/json")

    assert first.status_code == second.status_code == HTTPStatus.CREATED
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["msisdn"] == "+5491126624882"


async def test_attaching_an_email_credential_makes_an_account_non_anonymous(
    api_client: Any, patch_constance_limits: Any
) -> None:
    anonymous = await api_client.post("/api/v1/sessions/anonymous", {}, content_type="application/json")
    headers = {"Authorization": f"Bearer {anonymous.json()['access_token']}"}

    before = await api_client.get(USER_URL, headers=headers)
    assert before.json()["is_anonymous"] is True

    response = await api_client.post(
        f"{USER_URL}/credentials/email_password",
        {"email": "claimed@example.com", "password": "Claimed!12345"},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()["is_anonymous"] is False
    assert any(c["kind"] == "email_password" for c in response.json()["credentials"])


async def test_validate_token_reports_the_signed_in_user(
    api_client: Any, user: User, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user.email, "testpass123")

    response = await api_client.get(f"{USER_URL}/validate-token", headers=headers)

    assert response.json() == {"valid": True, "user_id": user.id}
