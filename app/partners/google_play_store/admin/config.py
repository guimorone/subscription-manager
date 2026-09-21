from typing import ClassVar

from django.contrib import admin

from partners.google_play_store.inlines import GooglePlayStoreScopesInline
from partners.google_play_store.models import GooglePlayStorePartner
from utils.admin import BaseSmallVolumeChildPolymorphicAdmin, PartnerAdminMixin


@admin.register(GooglePlayStorePartner)
class GooglePlayStorePartnerAdmin(PartnerAdminMixin, BaseSmallVolumeChildPolymorphicAdmin):
    base_model = GooglePlayStorePartner
    inlines: ClassVar[list[type]] = [GooglePlayStoreScopesInline]
    list_display = ("code", "is_active")
    search_fields = ("code", "description")
    fieldsets = (
        (None, {"fields": ("code", "description", "is_active")}),
        ("Configuration", {"fields": ("api_key", "credentials", "application_package_name")}),
    )
    actions_list: ClassVar[list[str]] = ["regenerate_all_api_keys"]
    actions_row: ClassVar[list[str]] = ["regenerate_api_key"]
    actions_detail: ClassVar[list[str]] = ["regenerate_api_key"]
