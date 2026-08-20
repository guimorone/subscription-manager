from typing import ClassVar, cast

from django.http import HttpRequest
from polymorphic.query import PolymorphicQuerySet

from subscriptions.models import Subscription
from utils.datasets import BaseDataset, BaseDatasetAdmin


class SubscriptionDatasetAdmin(BaseDatasetAdmin):
    search_fields: ClassVar[list[str]] = ["uuid", "partner__code", "status"]
    list_display: ClassVar[list[str]] = [
        "id",
        "partner",
        "status",
        "kind",
        "starts_at",
        "expires_at",
        "is_active",
        "is_trial",
        "allows_premium_access",
    ]
    list_display_links: ClassVar[list[str]] = ["id", "partner"]
    list_filter: ClassVar[list[str]] = ["status", "partner__code", "partner"]

    def get_queryset(self, request: HttpRequest) -> PolymorphicQuerySet[Subscription]:
        if obj_id := getattr(self, "extra_context", {}).get("object"):
            return cast(PolymorphicQuerySet[Subscription], super().get_queryset(request).filter(user__pk=obj_id))

        return cast(PolymorphicQuerySet[Subscription], super().get_queryset(request).none())


class SubscriptionDataset(BaseDataset):
    model = Subscription
    model_admin = SubscriptionDatasetAdmin
