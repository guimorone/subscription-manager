from typing import ClassVar

from django.contrib import admin

from partners.minu.models import MinuTransaction
from utils.admin import BaseAdmin


@admin.register(MinuTransaction)
class MinuTransactionAdmin(BaseAdmin):
    list_display = ("id", "transaction_id", "coupon_code", "external_identity", "redeemed_at")
    list_filter = ("redeemed_at", "linked_at")
    search_fields = ("id", "transaction_id", "external_identity", "coupon_code__code")
    autocomplete_fields: ClassVar[list[str]] = ["coupon_code"]
    fieldsets = (
        (None, {"fields": ("transaction_id", "coupon_code")}),
        ("Activation", {"fields": ("external_identity", "linked_at", "redeemed_at")}),
    )
