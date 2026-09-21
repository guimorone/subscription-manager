from http import HTTPStatus
from typing import Any

import pytest
from django.utils import timezone

pytestmark = pytest.mark.django_db(transaction=True)

PROFILES_URL = "/api/v1/user/profiles"
LOGIN_URL = "/api/v1/sessions/login"


async def _bearer(api_client: Any, user: Any) -> dict[str, str]:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _birthday_for_age(age: int) -> str:
    today = timezone.localdate()

    return today.replace(year=today.year - age).isoformat()


async def test_listing_profiles_requires_a_bearer(api_client: Any) -> None:
    assert (await api_client.get(PROFILES_URL)).status_code == HTTPStatus.UNAUTHORIZED


async def test_a_profile_can_be_created_and_listed(
    api_client: Any, user: Any, character: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    created = await api_client.post(
        PROFILES_URL,
        {"name": "Kid", "birthday": _birthday_for_age(8), "character_id": character.pk, "games": 30},
        content_type="application/json",
        headers=headers,
    )

    assert created.status_code == HTTPStatus.CREATED
    body = created.json()
    assert body["name"] == "Kid"
    assert body["age"] == 8
    assert body["character"]["id"] == character.pk
    assert body["limit"]["games"] == 30

    listed = await api_client.get(PROFILES_URL, headers=headers)
    assert [p["id"] for p in listed.json()] == [body["id"]]


async def test_a_profile_outside_the_character_age_range_is_rejected(
    api_client: Any, user: Any, character: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)
    character.age_from = 5
    character.age_to = 10
    await character.asave()

    response = await api_client.post(
        PROFILES_URL,
        {"name": "TooOld", "birthday": _birthday_for_age(30), "character_id": character.pk},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["error"]["code"] == "validation_error"


async def test_an_unknown_character_is_rejected(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        PROFILES_URL,
        {"name": "Kid", "birthday": _birthday_for_age(8), "character_id": 999999},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json()["error"]["reason"] == "character_not_found"


async def test_a_profile_can_be_updated_and_deleted(
    api_client: Any, user: Any, profile: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    updated = await api_client.patch(
        f"{PROFILES_URL}/{profile.pk}", {"name": "Renamed"}, content_type="application/json", headers=headers
    )
    assert updated.status_code == HTTPStatus.OK
    assert updated.json()["name"] == "Renamed"

    deleted = await api_client.delete(f"{PROFILES_URL}/{profile.pk}", headers=headers)
    assert deleted.status_code == HTTPStatus.NO_CONTENT

    assert (await api_client.get(f"{PROFILES_URL}/{profile.pk}", headers=headers)).status_code == HTTPStatus.NOT_FOUND


async def test_another_users_profile_is_indistinguishable_from_a_missing_one(
    api_client: Any, user_secondary: Any, profile: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user_secondary)

    others = await api_client.get(f"{PROFILES_URL}/{profile.pk}", headers=headers)
    missing = await api_client.get(f"{PROFILES_URL}/999999", headers=headers)

    assert others.status_code == missing.status_code == HTTPStatus.NOT_FOUND
    assert others.json()["error"] | {"request_id": ""} == missing.json()["error"] | {"request_id": ""}


async def test_the_character_image_is_exposed(
    api_client: Any, user: Any, profile: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(f"{PROFILES_URL}/{profile.pk}/character_image", headers=headers)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {
        "character_id": profile.character.pk,
        "image_url": profile.character.image_url,
    }
