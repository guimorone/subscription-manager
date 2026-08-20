from django.db.models import Q

from profiles.models import Character, Profile
from users.models import User


class ProfileService:
    @staticmethod
    async def get_character_by_name(name: str) -> Character | None:
        try:
            return await Character.objects.aget(name=name)
        except Character.DoesNotExist:
            return None

    @staticmethod
    async def get_characters_for_age(age: int) -> list[Character]:
        query = (Q(age_from__isnull=True) | Q(age_from__lte=age)) & (Q(age_to__isnull=True) | Q(age_to__gte=age))
        characters = Character.objects.filter(query)

        return [character async for character in characters]

    @staticmethod
    async def get_user_profiles(user: User) -> list[Profile]:
        profiles = Profile.objects.filter(user=user).select_related("character", "limit")

        return [profile async for profile in profiles]
