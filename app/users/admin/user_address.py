from typing import ClassVar

from django.contrib import admin

from users.models.user_address import UserAddress
from utils.admin import BaseAdmin


@admin.register(UserAddress)
class UserAddressAdmin(BaseAdmin):
    list_display = ("id", "user", "country", "state", "city", "zip_code")
    list_filter = ("country", "state", "city")
    search_fields = (
        "id",
        "user__id",
        "user__username",
        "user__email",
        "state",
        "city",
        "zip_code",
        "street",
    )
    fieldsets = (
        (None, {"fields": ("user",)}),
        (
            "Address",
            {"fields": ("street", "number", "neighbourhood", "country", "state", "city", "zip_code")},
        ),
    )
    autocomplete_fields: ClassVar[list[str]] = ["user"]
