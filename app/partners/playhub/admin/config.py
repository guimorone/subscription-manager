from typing import ClassVar

from django.contrib import admin

from partners.playhub.models import PlayhubPartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(PlayhubPartner)
class PlayhubPartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = PlayhubPartner
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        ("Configuration", {"fields": ("api_key", "username", "password", "plan_duration_in_days")}),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
