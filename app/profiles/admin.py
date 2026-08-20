from typing import Any, ClassVar

from django.contrib import admin
from django.utils.html import format_html
from unfold.contrib.filters.admin import RangeNumericFilter
from unfold.decorators import display

from profiles.inlines import ProfileLimitInline
from profiles.models import Character, Profile, ProfileLimit
from utils.admin import BaseAdmin, BaseSmallVolumeAdmin


@admin.register(Character)
class CharacterAdmin(BaseSmallVolumeAdmin):
    list_display = ("name", "age_from", "age_to", "image")
    list_filter = (("age_from", RangeNumericFilter), ("age_to", RangeNumericFilter))
    search_fields = ("name",)
    fieldsets = ((None, {"fields": ("name", "age_from", "age_to", "image_url", "image_preview")}),)
    readonly_fields = ("image_preview",)

    @display(header=True, description="Description")
    def image(self, obj: Character) -> list[Any]:
        return [
            "",
            "",
            "Image",
            {"path": obj.image_url, "squared": True, "borderless": True, "width": 192, "height": 144},
        ]

    @display(description="Image Preview")
    def image_preview(self, obj: Character) -> str:
        if not obj.pk:
            return "Save the character to see the image preview."

        return format_html(
            '<img src="{}" width="768" height="576" style="object-fit: cover; border-radius: 4px;" />', obj.image_url
        )


@admin.register(Profile)
class ProfileAdmin(BaseAdmin):
    list_display = ("name", "user", "age", "birthday", "character_description")
    search_fields = ("name", "user__username", "user__email", "character__name")
    list_filter = ("character", "birthday")
    inlines: ClassVar[list[type]] = [ProfileLimitInline]
    autocomplete_fields: ClassVar[list[str]] = ["user", "character"]
    fieldsets = ((None, {"fields": ("user", "name", "birthday", "character", "character_image_preview")}),)
    readonly_fields = ("character_image_preview",)

    @display(header=True, description="Character")
    def character_description(self, obj: Profile) -> list[Any]:
        return [
            str(obj.character),
            obj.character.get_age_range_text(),
            "Character Image",
            {"path": obj.character.image_url, "squared": True, "borderless": True, "width": 64, "height": 48},
        ]

    @display(header=True, description="Character Image Preview")
    def character_image_preview(self, obj: Profile) -> str:
        if not obj.pk or not obj.character:
            return "Save the profile with a character to see the image preview."

        return format_html(
            '<img src="{}" width="768" height="576" style="object-fit: cover; border-radius: 4px;" />',
            obj.character.image_url,
        )


@admin.register(ProfileLimit)
class ProfileLimitAdmin(BaseAdmin):
    list_display = ("profile", "all_activities", "games", "books", "videos")
    search_fields = ("profile__name", "profile__user__username", "profile__user__email")
