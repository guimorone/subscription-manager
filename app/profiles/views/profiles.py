from http import HTTPStatus

from django.http import HttpRequest
from ninja import Router, Status

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from profiles.models import Profile
from profiles.schemas import (
    CharacterImageResponse,
    ProfileCreateData,
    ProfileCreateRequest,
    ProfileResponse,
    ProfileUpdateData,
    ProfileUpdateRequest,
)
from profiles.service import ProfileService
from utils.exceptions import HTTPNotFoundException

router = Router()


def _to_response(profile: Profile) -> ProfileResponse:
    return ProfileResponse.from_orm(profile)


async def _owned_profile(request: HttpRequest, profile_id: int) -> Profile:
    """An unknown id and someone else's id both raise the same error, so neither can be probed."""
    profile = await ProfileService.get_user_profile(request.auth, profile_id)
    if profile is None:
        raise HTTPNotFoundException()

    return profile


@router.get(
    "",
    auth=jwt_bearer,
    response={200: list[ProfileResponse], **ERROR_RESPONSES},
    summary="List the signed-in account's profiles",
    operation_id="listProfiles",
)
async def list_profiles(request: HttpRequest) -> list[ProfileResponse]:
    return [_to_response(profile) for profile in await ProfileService.get_user_profiles(request.auth)]


@router.post(
    "",
    auth=jwt_bearer,
    response={HTTPStatus.CREATED: ProfileResponse, **ERROR_RESPONSES},
    summary="Create a profile",
    description="Rejected when the birthday falls outside the chosen character's age range.",
    operation_id="createProfile",
)
async def create_profile(request: HttpRequest, payload: ProfileCreateRequest) -> Status[ProfileResponse]:
    profile = await ProfileService.create_profile(request.auth, ProfileCreateData(**payload.dict()))

    return Status(HTTPStatus.CREATED, _to_response(await _owned_profile(request, profile.pk)))


@router.get(
    "/{int:profile_id}",
    auth=jwt_bearer,
    response={200: ProfileResponse, **ERROR_RESPONSES},
    summary="Read one profile",
    operation_id="getProfile",
)
async def get_profile(request: HttpRequest, profile_id: int) -> ProfileResponse:
    return _to_response(await _owned_profile(request, profile_id))


@router.patch(
    "/{int:profile_id}",
    auth=jwt_bearer,
    response={200: ProfileResponse, **ERROR_RESPONSES},
    summary="Update one profile",
    description="Rejected when the resulting birthday and character combination is out of range.",
    operation_id="updateProfile",
)
async def update_profile(request: HttpRequest, profile_id: int, payload: ProfileUpdateRequest) -> ProfileResponse:
    profile = await _owned_profile(request, profile_id)
    await ProfileService.update_profile(profile, ProfileUpdateData(**payload.dict(exclude_unset=True)))

    return _to_response(await _owned_profile(request, profile_id))


@router.delete(
    "/{int:profile_id}",
    auth=jwt_bearer,
    response={HTTPStatus.NO_CONTENT: None, **ERROR_RESPONSES},
    summary="Delete one profile",
    operation_id="deleteProfile",
)
async def delete_profile(request: HttpRequest, profile_id: int) -> Status[None]:
    await ProfileService.delete_profile(await _owned_profile(request, profile_id))

    return Status(HTTPStatus.NO_CONTENT, None)


@router.get(
    "/{int:profile_id}/character_image",
    auth=jwt_bearer,
    response={200: CharacterImageResponse, **ERROR_RESPONSES},
    summary="Read the profile's character image",
    operation_id="getProfileCharacterImage",
)
async def get_profile_character_image(request: HttpRequest, profile_id: int) -> CharacterImageResponse:
    profile = await _owned_profile(request, profile_id)

    return CharacterImageResponse(character_id=profile.character.pk, image_url=profile.character.image_url)
