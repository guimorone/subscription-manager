from typing import ClassVar

from django.contrib import admin

from authentication.models import DeviceCodeSession, JWTSession
from utils.admin import BaseAdmin


@admin.register(JWTSession)
class JwtSessionAdmin(BaseAdmin):
    list_display = ("id", "uuid", "user", "created_at", "updated_at")
    list_filter = ("created_at", "updated_at")
    search_fields = ("uuid", "user__username", "user__email")
    readonly_fields = ("uuid", "created_at", "updated_at")
    autocomplete_fields: ClassVar[list[str]] = ["user"]
    fieldsets = ((None, {"fields": ("uuid", "user", "created_at", "updated_at")}),)


@admin.register(DeviceCodeSession)
class DeviceCodeAdmin(BaseAdmin):
    list_display = ("id", "code", "partner", "jwt_session", "created_at", "updated_at")
    list_filter = ("created_at", "updated_at")
    search_fields = ("code", "partner__code", "jwt_session__uuid")
    readonly_fields = ("code", "created_at", "updated_at")
    autocomplete_fields: ClassVar[list[str]] = ["partner", "jwt_session"]
    fieldsets = ((None, {"fields": ("code", "partner", "jwt_session", "created_at", "updated_at")}),)
