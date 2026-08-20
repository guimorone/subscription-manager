from typing import ClassVar

from django.contrib import admin

from partners.samsung_galaxy_store.models import SamsungGalaxyStorePartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(SamsungGalaxyStorePartner)
class SamsungGalaxyStorePartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = SamsungGalaxyStorePartner
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        (
            "Configuration",
            {
                "fields": (
                    "api_key",
                    "api_base_url",
                    "service_account_id",
                    "public_key",
                    "private_key",
                    "package_name",
                )
            },
        ),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
