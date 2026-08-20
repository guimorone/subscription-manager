"""Forms for django-polymorphic admin, styled with Unfold."""

from typing import Any

from polymorphic.admin.forms import PolymorphicModelChoiceForm
from unfold.widgets import UnfoldAdminRadioSelectWidget


class UnfoldPolymorphicModelChoiceForm(PolymorphicModelChoiceForm):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["ct_id"].widget = UnfoldAdminRadioSelectWidget()
