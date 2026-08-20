from typing import ClassVar

from profiles.models import Profile, ProfileLimit
from utils.inlines import BaseStackedInline


class ProfileInline(BaseStackedInline):
    model = Profile
    fields = ("name", "birthday", "character")
    autocomplete_fields: ClassVar[list[str]] = ["character"]


class ProfileLimitInline(BaseStackedInline):
    model = ProfileLimit
    fields = ("all_activities", "games", "books", "videos")
    max_num = 1
