from django.http import HttpRequest
from ninja import Field, Query, Router, Schema

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from profiles.models import Character
from profiles.schemas import CharacterResponse
from profiles.service import ProfileService

router = Router()


class CharacterQuery(Schema):
    age: int | None = Field(
        None, ge=0, le=150, description="Keep only characters whose age range contains this age. Omit for all of them."
    )


def _to_response(character: Character) -> CharacterResponse:
    return CharacterResponse(
        id=character.pk,
        name=character.name,
        age_from=character.age_from,
        age_to=character.age_to,
        image_url=character.image_url,
    )


@router.get(
    "/characters",
    auth=jwt_bearer,
    response={200: list[CharacterResponse], **ERROR_RESPONSES},
    summary="List the selectable characters",
    description="An open-ended age bound counts as matching, so a character with no age_to suits every older age.",
    operation_id="listCharacters",
)
async def list_characters(request: HttpRequest, filters: Query[CharacterQuery]) -> list[CharacterResponse]:
    characters = (
        await ProfileService.get_characters_for_age(filters.age)
        if filters.age is not None
        else await ProfileService.get_characters()
    )

    return [_to_response(character) for character in characters]
