from typing import ClassVar

from django.contrib import admin

from partners.samsung_tv.models import SamsungTvPartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(SamsungTvPartner)
class SamsungTvPartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = SamsungTvPartner
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        ("Configuration", {"fields": ("api_key", "app_security_key")}),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
