from typing import ClassVar

from django.contrib import admin

from subscriptions.models import SubscriptionPeriod
from utils.admin import BaseAdmin


@admin.register(SubscriptionPeriod)
class SubscriptionPeriodAdmin(BaseAdmin):
    list_display = ("id", "subscription", "starts_at", "ends_at", "generated_for", "transaction_id", "amount")
    list_filter = ("generated_for",)
    search_fields = (
        "subscription__uuid",
        "transaction_id",
        "subscription__user__username",
        "subscription__user__email",
    )
    fieldsets = (
        (None, {"fields": ("subscription", "generated_for")}),
        ("Period Dates", {"fields": ("starts_at", "ends_at")}),
        ("Transaction", {"fields": ("transaction_id", "amount")}),
    )
    autocomplete_fields: ClassVar[list[str]] = ["subscription"]
