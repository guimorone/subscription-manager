from typing import ClassVar

from django.core.exceptions import ValidationError
from django.forms import CharField, ModelForm
from unfold.widgets import UnfoldAdminTextInputWidget

from users.models.user_identity_document import UserIdentityDocument
from utils.inlines import BaseStackedInline


class UserIdentityDocumentInlineForm(ModelForm):
    identity_code = CharField(
        required=True,
        help_text="Enter the identity code. It will be encrypted and validated automatically.",
        widget=UnfoldAdminTextInputWidget(),
    )

    class Meta:
        model = UserIdentityDocument
        fields: ClassVar[list[str]] = ["kind", "identity_code"]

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


class UserIdentityDocumentInline(BaseStackedInline):
    model = UserIdentityDocument
    form = UserIdentityDocumentInlineForm
    fields = ("kind", "identity_code")
