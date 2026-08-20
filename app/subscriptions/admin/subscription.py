from typing import Any, ClassVar

from django.contrib import admin
from django.http import HttpRequest

from subscriptions.inlines import SubscriptionPeriodInline
from subscriptions.models import (
    AppleAppStoreSubscription,
    DigibleSubscription,
    GooglePlayStoreSubscription,
    InternalSubscription,
    MinuSubscription,
    PlayhubSubscription,
    RokuSubscription,
    SamsungGalaxyStoreSubscription,
    SamsungTvSubscription,
    StripeSubscription,
    Subscription,
    VindiSubscription,
    VizioSubscription,
    WisterSubscription,
)
from utils.admin import BaseChildPolymorphicAdmin, BaseParentPolymorphicAdmin, PartnerCodeFilterMixin


class SubscriptionAdminMixin(PartnerCodeFilterMixin):
    inlines: ClassVar[list[type]] = [SubscriptionPeriodInline]
    autocomplete_fields: ClassVar[list[str]] = ["user"]

    def get_fieldsets(self, request: HttpRequest, obj=None) -> list[tuple[str | None, dict[str, Any]]]:
        fieldsets = super().get_fieldsets(request, obj)
        fieldsets_list = list(fieldsets)
        for i, (title, fieldset_dict) in enumerate(fieldsets_list):
            if "fields" in fieldset_dict and "expires_at" in fieldset_dict["fields"]:
                fieldset_dict = dict(fieldset_dict)
                fieldset_dict["description"] = (
                    "The 'Starts At' and 'Expires At' fields are automatically calculated from the latest subscription period."
                )
                fieldsets_list[i] = (title, fieldset_dict)

        return fieldsets_list


class BaseSubscriptionChildPolymorphicAdmin(SubscriptionAdminMixin, BaseChildPolymorphicAdmin):
    readonly_fields = ("uuid", "kind", "starts_at", "expires_at", "allows_premium_access")


@admin.register(Subscription)
class SubscriptionAdmin(SubscriptionAdminMixin, BaseParentPolymorphicAdmin):
    base_model = Subscription
    child_models = (
        InternalSubscription,
        AppleAppStoreSubscription,
        DigibleSubscription,
        GooglePlayStoreSubscription,
        MinuSubscription,
        PlayhubSubscription,
        RokuSubscription,
        SamsungGalaxyStoreSubscription,
        SamsungTvSubscription,
        StripeSubscription,
        VindiSubscription,
        VizioSubscription,
        WisterSubscription,
    )
    list_display = (
        "id",
        "user",
        "partner",
        "status",
        "kind",
        "sku",
        "starts_at",
        "expires_at",
        "is_active",
        "is_trial",
        "allows_premium_access",
    )
    list_filter = ("status", "partner__code", "partner")
    search_fields = ("uuid", "user__username", "user__email", "partner__code")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "uuid",
                    "user",
                    "partner",
                    "status",
                    "kind",
                    "starts_at",
                    "expires_at",
                    "is_active",
                    "is_trial",
                    "allows_premium_access",
                )
            },
        ),
    )
    readonly_fields = ("uuid", "kind", "starts_at", "expires_at", "is_active", "is_trial", "allows_premium_access")


@admin.register(InternalSubscription)
class InternalSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = InternalSubscription
    fieldsets = (
        (None, {"fields": ("uuid", "user", "partner", "status", "starts_at", "expires_at", "allows_premium_access")}),
    )


@admin.register(AppleAppStoreSubscription)
class AppleAppStoreSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = AppleAppStoreSubscription


@admin.register(DigibleSubscription)
class DigibleSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = DigibleSubscription


@admin.register(GooglePlayStoreSubscription)
class GooglePlayStoreSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = GooglePlayStoreSubscription


@admin.register(MinuSubscription)
class MinuSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = MinuSubscription


@admin.register(PlayhubSubscription)
class PlayhubSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = PlayhubSubscription


@admin.register(RokuSubscription)
class RokuSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = RokuSubscription


@admin.register(SamsungGalaxyStoreSubscription)
class SamsungGalaxyStoreSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = SamsungGalaxyStoreSubscription


@admin.register(SamsungTvSubscription)
class SamsungTvSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = SamsungTvSubscription


@admin.register(StripeSubscription)
class StripeSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = StripeSubscription


@admin.register(VindiSubscription)
class VindiSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = VindiSubscription


@admin.register(VizioSubscription)
class VizioSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = VizioSubscription


@admin.register(WisterSubscription)
class WisterSubscriptionAdmin(BaseSubscriptionChildPolymorphicAdmin):
    base_model = WisterSubscription
