from typing import ClassVar

from django.contrib import admin

from partners.digible.models import DigiblePartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(DigiblePartner)
class DigiblePartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = DigiblePartner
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
                    "endpoint",
                    "endpoint_claro_co",
                    "endpoint_cancellation",
                    "username",
                    "password",
                    "digible_partner_id",
                )
            },
        ),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
