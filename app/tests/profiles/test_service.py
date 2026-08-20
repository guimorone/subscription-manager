from typing import Any

import pytest

from profiles.models import Character, Profile
from profiles.service import ProfileService


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_character_by_name_found(character: Character) -> None:
    result = await ProfileService.get_character_by_name(character.name)
    assert result is not None
    assert result.name == character.name


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_character_by_name_not_found() -> None:
    result = await ProfileService.get_character_by_name("Nonexistent")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("age", "age_from", "age_to", "expected_count"),
    [
        (10, 0, 12, 1),
        (5, None, 10, 1),
        (20, 18, None, 1),
        (100, 0, 12, 0),
    ],
)
async def test_get_characters_for_age(
    age: int, age_from: int | None, age_to: int | None, expected_count: int, db: Any
) -> None:
    char = await Character.objects.acreate(
        name=f"Char{age}_{age_from}_{age_to}",
        age_from=age_from,
        age_to=age_to,
        image_url="https://example.com/img.png",
    )
    result = await ProfileService.get_characters_for_age(age)
    assert sum(1 for c in result if c.id == char.id) == expected_count


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_profiles(user: Any, profile: Profile) -> None:
    result = await ProfileService.get_user_profiles(user)
    assert len(result) >= 1
    assert any(p.id == profile.id for p in result)
