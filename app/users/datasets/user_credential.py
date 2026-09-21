from typing import ClassVar, cast

from django.http import HttpRequest
from polymorphic.query import PolymorphicQuerySet

from users.models.user_credential import UserCredential
from utils.datasets import BaseDataset, BaseDatasetAdmin


class UserCredentialDatasetAdmin(BaseDatasetAdmin):
    search_fields: ClassVar[list[str]] = ["kind", "phonenumberusercredential__msisdn"]
    list_display: ClassVar[list[str]] = ["id", "kind", "value"]
    list_display_links: ClassVar[list[str]] = ["id", "kind"]

    def get_queryset(self, request: HttpRequest) -> PolymorphicQuerySet[UserCredential]:
        if obj_id := getattr(self, "extra_context", {}).get("object"):
            return cast(PolymorphicQuerySet[UserCredential], super().get_queryset(request).filter(user__pk=obj_id))

        return cast(PolymorphicQuerySet[UserCredential], super().get_queryset(request).none())


class UserCredentialDataset(BaseDataset):
    model = UserCredential
    model_admin = UserCredentialDatasetAdmin
