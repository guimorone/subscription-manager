from http import HTTPStatus
from typing import Any

import pytest

from profiles.models import Character

pytestmark = pytest.mark.django_db(transaction=True)

URL = "/api/v1/content/characters"
LOGIN_URL = "/api/v1/sessions/login"


async def _bearer(api_client: Any, user: Any) -> dict[str, str]:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_listing_characters_requires_a_bearer(api_client: Any) -> None:
    assert (await api_client.get(URL)).status_code == HTTPStatus.UNAUTHORIZED


async def test_every_character_is_listed_without_a_filter(
    api_client: Any, user: Any, character: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(URL, headers=headers)

    assert response.status_code == HTTPStatus.OK
    assert [row["name"] for row in response.json()] == [character.name]


async def test_the_age_filter_keeps_open_ended_ranges(
    api_client: Any, user: Any, character: Any, patch_constance_limits: Any
) -> None:
    await Character.objects.acreate(name="Teen", age_from=13, age_to=None, image_url="https://example.com/t.png")
    headers = await _bearer(api_client, user)

    young = await api_client.get(URL, {"age": 5}, headers=headers)
    older = await api_client.get(URL, {"age": 40}, headers=headers)

    assert [row["name"] for row in young.json()] == [character.name]
    assert [row["name"] for row in older.json()] == ["Teen"]


async def test_an_out_of_bounds_age_is_a_validation_error(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(URL, {"age": -1}, headers=headers)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["error"]["code"] == "validation_error"
