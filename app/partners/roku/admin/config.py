from typing import ClassVar

from django.contrib import admin

from partners.roku.inlines import RokuPartnerChannelApiKeysInline
from partners.roku.models import RokuPartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(RokuPartner)
class RokuPartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = RokuPartner
    inlines: ClassVar[list[type]] = [RokuPartnerChannelApiKeysInline]
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        ("Configuration", {"fields": ("api_key",)}),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
