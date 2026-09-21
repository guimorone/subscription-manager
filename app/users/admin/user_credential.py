from typing import ClassVar

from django.contrib import admin

from users.models.user_credential import (
    PartnerUserIdCredential,
    PhoneNumberUserCredential,
    StripeCustomerUserCredential,
    UserCredential,
)
from utils.admin import BaseChildPolymorphicAdmin, BaseParentPolymorphicAdmin


@admin.register(UserCredential)
class UserCredentialAdmin(BaseParentPolymorphicAdmin):
    base_model = UserCredential
    child_models = (PhoneNumberUserCredential, StripeCustomerUserCredential, PartnerUserIdCredential)
    list_display = ("id", "user", "kind", "value")
    search_fields = ("id", "user__id", "user__username", "user__email", "phonenumberusercredential__msisdn")
    fieldsets = ((None, {"fields": ("user", "kind")}),)
    autocomplete_fields: ClassVar[list[str]] = ["user"]


@admin.register(PhoneNumberUserCredential)
class PhoneNumberUserCredentialAdmin(BaseChildPolymorphicAdmin):
    base_model = PhoneNumberUserCredential
    empty_value_display = "—"
    list_display = ("id", "user", "partner", "msisdn", "carrier_id")
    list_filter = ("partner",)
    search_fields = ("id", "msisdn", "carrier_id", "user__id", "user__username")
    fieldsets = (
        (None, {"fields": ("user",)}),
        ("Phone Number Credential", {"fields": ("partner", "msisdn", "carrier_id", "pin_code")}),
    )
    autocomplete_fields: ClassVar[list[str]] = ["user", "partner"]


@admin.register(StripeCustomerUserCredential)
class StripeCustomerUserCredentialAdmin(BaseChildPolymorphicAdmin):
    base_model = StripeCustomerUserCredential
    empty_value_display = "—"
    list_display = ("id", "user", "partner", "customer_id")
    list_filter = ("partner",)
    search_fields = ("id", "customer_id", "user__id", "user__username", "user__email")
    fieldsets = (
        (None, {"fields": ("user",)}),
        ("Stripe Customer", {"fields": ("partner", "customer_id")}),
    )
    autocomplete_fields: ClassVar[list[str]] = ["user", "partner"]


@admin.register(PartnerUserIdCredential)
class PartnerUserIdCredentialAdmin(BaseChildPolymorphicAdmin):
    base_model = PartnerUserIdCredential
    list_display = ("id", "user", "partner", "external_user_id")
    list_filter = ("partner",)
    search_fields = ("id", "external_user_id", "user__id", "user__username", "user__email")
    fieldsets = (
        (None, {"fields": ("user",)}),
        ("Partner User", {"fields": ("partner", "external_user_id")}),
    )
    autocomplete_fields: ClassVar[list[str]] = ["user", "partner"]
