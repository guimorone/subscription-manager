from typing import ClassVar

from django.contrib import admin

from users.models.user_credential import PhoneNumberUserCredential, UserCredential
from utils.admin import BaseChildPolymorphicAdmin, BaseParentPolymorphicAdmin


@admin.register(UserCredential)
class UserCredentialAdmin(BaseParentPolymorphicAdmin):
    base_model = UserCredential
    child_models = (PhoneNumberUserCredential,)
    list_display = ("id", "user", "kind", "value")
    search_fields = ("id", "user__id", "user__username", "user__email", "phonenumberusercredential__msisdn")
    fieldsets = ((None, {"fields": ("user", "kind")}),)
    autocomplete_fields: ClassVar[list[str]] = ["user"]


@admin.register(PhoneNumberUserCredential)
class PhoneNumberUserCredentialAdmin(BaseChildPolymorphicAdmin):
    base_model = PhoneNumberUserCredential
    list_display = ("id", "user", "partner", "msisdn", "carrier_id")
    list_filter = ("partner",)
    search_fields = ("id", "msisdn", "carrier_id", "user__id", "user__username")
    fieldsets = (
        (None, {"fields": ("user", "partner")}),
        ("Phone Number Credential", {"fields": ("msisdn", "carrier_id", "pin_code")}),
    )
    autocomplete_fields: ClassVar[list[str]] = ["user", "partner"]
