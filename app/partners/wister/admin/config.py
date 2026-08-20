from typing import ClassVar

from django.contrib import admin

from partners.wister.models import WisterPartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(WisterPartner)
class WisterPartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = WisterPartner
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        ("Configuration", {"fields": ("api_key", "username", "password")}),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
