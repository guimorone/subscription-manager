from asgiref.sync import sync_to_async
from django.db.models import Q

from profiles.exceptions import CharacterNotFoundError
from profiles.models import Character, Profile, ProfileLimit
from profiles.schemas import ProfileCreateData, ProfileUpdateData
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

    @staticmethod
    async def get_characters() -> list[Character]:
        return [character async for character in Character.objects.all()]

    @staticmethod
    async def get_user_profile(user: User, profile_id: int) -> Profile | None:
        """Scoped to the owner, so another user's profile is indistinguishable from a missing one."""
        try:
            return await Profile.objects.select_related("character", "limit").aget(pk=profile_id, user=user)
        except Profile.DoesNotExist:
            return None

    @staticmethod
    async def create_profile(user: User, data: ProfileCreateData) -> Profile:
        """Create a profile, enforcing the character's age range that BaseModel.save would otherwise skip."""
        character = await ProfileService._resolve_character(data.character_id)
        profile = Profile(user=user, name=data.name, birthday=data.birthday, character=character)
        await sync_to_async(profile.full_clean)()
        await profile.asave()
        await ProfileService._apply_limit(profile, data)

        return profile

    @staticmethod
    async def update_profile(profile: Profile, data: ProfileUpdateData) -> Profile:
        if data.name is not None:
            profile.name = data.name
        if data.birthday is not None:
            profile.birthday = data.birthday
        if data.character_id is not None:
            profile.character = await ProfileService._resolve_character(data.character_id)

        await sync_to_async(profile.full_clean)()
        await profile.asave()
        await ProfileService._apply_limit(profile, data)

        return profile

    @staticmethod
    async def delete_profile(profile: Profile) -> None:
        await profile.adelete()

    @staticmethod
    async def _resolve_character(character_id: int) -> Character:
        try:
            return await Character.objects.aget(pk=character_id)
        except Character.DoesNotExist as error:
            raise CharacterNotFoundError() from error

    @staticmethod
    async def _apply_limit(profile: Profile, data: ProfileCreateData | ProfileUpdateData) -> None:
        fields = {
            name: getattr(data, name)
            for name in ("all_activities", "games", "books", "videos")
            if getattr(data, name, None) is not None
        }
        if not fields:
            return

        await ProfileLimit.objects.aupdate_or_create(profile=profile, defaults=fields)
