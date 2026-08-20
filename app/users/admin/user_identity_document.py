from typing import ClassVar

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms import CharField, ModelForm
from unfold.widgets import UnfoldAdminTextInputWidget

from users.models.user_identity_document import UserIdentityDocument
from utils.admin import BaseAdmin


class UserIdentityDocumentForm(ModelForm):
    identity_code = CharField(
        required=True,
        help_text="Enter the identity code. It will be encrypted and validated automatically.",
        widget=UnfoldAdminTextInputWidget(),
    )

    class Meta:
        model = UserIdentityDocument
        fields: ClassVar[list[str]] = ["user", "kind", "identity_code"]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["identity_code"].initial = self.instance.identity_code

    def clean(self) -> dict:
        cleaned_data = super().clean()
        if not cleaned_data:
            return {}

        identity_code = cleaned_data.get("identity_code")
        kind = cleaned_data.get("kind")

        if identity_code and kind:
            self.instance.kind = kind
            self.instance.identity_code = identity_code
            try:
                self.instance.full_clean()
            except ValidationError as e:
                if hasattr(e, "error_dict"):
                    for field, errors in e.error_dict.items():
                        for error in errors:
                            self.add_error(field, error)
                else:
                    self.add_error("identity_code", e)

        return cleaned_data


@admin.register(UserIdentityDocument)
class UserIdentityDocumentAdmin(BaseAdmin):
    form = UserIdentityDocumentForm
    list_display = ("id", "user", "kind", "indexed_code")
    list_filter = ("kind",)
    search_fields = ("id", "user__id", "user__username", "user__email", "kind", "indexed_code", "hashed_code")
    fieldsets = (
        (None, {"fields": ("user", "kind", "identity_code")}),
        ("Identity Document Info", {"fields": ("indexed_code", "hashed_code")}),
    )
    readonly_fields = ("indexed_code", "hashed_code")
    autocomplete_fields: ClassVar[list[str]] = ["user"]
