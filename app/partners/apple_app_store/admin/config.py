from typing import ClassVar

from django.contrib import admin

from partners.apple_app_store.models import AppleAppStorePartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(AppleAppStorePartner)
class AppleAppStorePartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = AppleAppStorePartner
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        (
            "Configuration",
            {"fields": ("api_key", "bundle_id", "web_bundle_id", "private_key", "issuer_id", "key_id")},
        ),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
