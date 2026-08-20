import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from profiles.models import Character, Profile, ProfileLimit


@pytest.mark.django_db
def test_character_str(character: Character) -> None:
    assert str(character) == character.name


@pytest.mark.django_db
def test_character_clean_validates_age_range(character: Character) -> None:
    character.age_from = 10
    character.age_to = 5
    with pytest.raises(ValidationError) as exc:
        character.clean()
    assert "Age to must be greater than or equal to age from." in str(exc.value)


@pytest.mark.django_db
def test_character_get_age_range_text(character: Character) -> None:
    character.age_from = 5
    character.age_to = 10
    assert character.get_age_range_text() == "5 to 10"

    character.age_from = 0
    assert character.get_age_range_text() == "0 to 10"

    character.age_to = None
    assert character.get_age_range_text() == "0 to Unlimited"


@pytest.mark.django_db
def test_profile_str(profile: Profile) -> None:
    assert str(profile) == f"{profile.name} - {profile.user}"


@pytest.mark.django_db
def test_profile_age_property(profile: Profile) -> None:
    profile.birthday = timezone.now().date().replace(year=timezone.now().year - 10)
    assert profile.age == 10


@pytest.mark.django_db
def test_profile_clean_validates_age_against_character(profile: Profile) -> None:
    profile.birthday = timezone.now().date().replace(year=timezone.now().year - 4)  # 4 years old
    profile.character.age_from = 5
    profile.character.age_to = 10
    profile.character.save()

    with pytest.raises(ValidationError) as exc:
        profile.clean()
    assert "below the character's minimum age" in str(exc.value)

    profile.birthday = timezone.now().date().replace(year=timezone.now().year - 11)  # 11 years old
    with pytest.raises(ValidationError) as exc:
        profile.clean()
    assert "exceeds the character's maximum age" in str(exc.value)


@pytest.mark.django_db
def test_profile_limit_str(profile_limit: ProfileLimit) -> None:
    assert str(profile_limit) == (
        f"All activities: {profile_limit.all_activities}, "
        f"games: {profile_limit.games}, "
        f"videos: {profile_limit.videos}, "
        f"books: {profile_limit.books}"
    )
