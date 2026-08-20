from typing import ClassVar

from django.contrib import admin

from users.models.user_agreement import UserAgreement
from utils.admin import BaseAdmin


@admin.register(UserAgreement)
class UserAgreementAdmin(BaseAdmin):
    list_display = ("id", "user", "kind", "version", "agreed_at")
    list_filter = ("kind", "agreed_at")
    search_fields = ("id", "user__id", "user__username", "user__email", "kind", "version")
    fieldsets = ((None, {"fields": ("user", "kind", "version", "agreed_at")}),)
    autocomplete_fields: ClassVar[list[str]] = ["user"]
