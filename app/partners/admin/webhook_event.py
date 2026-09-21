from typing import ClassVar

from django.contrib import admin

from partners.models import WebhookEvent
from utils.admin import BaseAdmin


@admin.register(WebhookEvent)
class WebhookEventAdmin(BaseAdmin):
    list_display = ("id", "partner_code", "status", "created_at")
    list_filter = ("status", "partner_code")
    search_fields = ("id", "partner_code", "error_message")
    autocomplete_fields: ClassVar[list[str]] = ["partner"]
    fieldsets = (
        (None, {"fields": ("partner", "partner_code", "status")}),
        ("Delivery", {"fields": ("error_message", "details")}),
    )

    def has_add_permission(self, request) -> bool:
        return False
