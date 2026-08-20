from typing import ClassVar

from subscriptions.models import SubscriptionPeriod
from utils.inlines import BaseStackedInline


class SubscriptionPeriodInline(BaseStackedInline):
    model = SubscriptionPeriod
    fields = ("starts_at", "ends_at", "generated_for", "transaction_id", "amount")
    ordering: ClassVar[list[str]] = ["-ends_at"]
