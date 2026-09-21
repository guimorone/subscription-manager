from datetime import date

from ninja import Field, Schema
from pydantic import BaseModel


class ProfileCreateData(BaseModel):
    name: str
    birthday: date
    character_id: int
    all_activities: int | None = None
    games: int | None = None
    books: int | None = None
    videos: int | None = None


class ProfileUpdateData(BaseModel):
    name: str | None = None
    birthday: date | None = None
    character_id: int | None = None
    all_activities: int | None = None
    games: int | None = None
    books: int | None = None
    videos: int | None = None


class CharacterResponse(Schema):
    id: int
    name: str
    age_from: int | None = Field(None, description="Lowest age this character may be chosen for.")
    age_to: int | None = Field(None, description="Highest age this character may be chosen for.")
    image_url: str


class CharacterImageResponse(Schema):
    character_id: int
    image_url: str


class ProfileLimitResponse(Schema):
    all_activities: int | None = None
    games: int | None = None
    books: int | None = None
    videos: int | None = None


class ProfileResponse(Schema):
    id: int
    name: str
    birthday: date
    age: int = Field(description="Derived from the birthday in the project's timezone.")
    character: CharacterResponse
    limit: ProfileLimitResponse | None = None


class ProfileCreateRequest(Schema):
    name: str = Field(min_length=1)
    birthday: date = Field(description="Used to check the chosen character's age range.")
    character_id: int = Field(description="Which character this profile presents as.")
    all_activities: int | None = Field(None, ge=0, description="Daily minutes across everything.")
    games: int | None = Field(None, ge=0)
    books: int | None = Field(None, ge=0)
    videos: int | None = Field(None, ge=0)


class ProfileUpdateRequest(Schema):
    name: str | None = Field(None, min_length=1)
    birthday: date | None = None
    character_id: int | None = None
    all_activities: int | None = Field(None, ge=0)
    games: int | None = Field(None, ge=0)
    books: int | None = Field(None, ge=0)
    videos: int | None = Field(None, ge=0)
