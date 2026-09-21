from typing import ClassVar

from django.contrib import admin

from partners.models import (
    AppleAppStorePartner,
    DigiblePartner,
    GooglePlayStorePartner,
    InternalPartner,
    MinuPartner,
    Partner,
    PlayhubPartner,
    RokuPartner,
    SamsungGalaxyStorePartner,
    SamsungTvPartner,
    StripePartner,
    VindiPartner,
    VizioPartner,
    WisterPartner,
)
from utils.admin import BaseSmallVolumeParentPolymorphicAdmin, PartnerAdminMixin


@admin.register(Partner)
class PartnerAdmin(PartnerAdminMixin, BaseSmallVolumeParentPolymorphicAdmin):
    base_model = Partner
    child_models = (
        InternalPartner,
        AppleAppStorePartner,
        DigiblePartner,
        GooglePlayStorePartner,
        MinuPartner,
        PlayhubPartner,
        RokuPartner,
        SamsungGalaxyStorePartner,
        SamsungTvPartner,
        StripePartner,
        VindiPartner,
        VizioPartner,
        WisterPartner,
    )
    list_display = ("code", "api_key_suffix", "is_active")
    list_filter = ("is_active", "code")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        ("Configuration", {"fields": ("api_key",)}),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
