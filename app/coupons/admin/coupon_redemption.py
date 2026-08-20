from typing import ClassVar

from django.contrib import admin
from django.http import HttpRequest

from coupons.models import CouponRedemption
from utils.admin import BaseAdmin


@admin.register(CouponRedemption)
class CouponRedemptionAdmin(BaseAdmin):
    list_display = ("id", "coupon_code", "user", "subscription", "country", "redeemed_at")
    list_filter = ("country",)
    search_fields = ("coupon_code__code", "user__username", "user__email")
    autocomplete_fields: ClassVar[list[str]] = ["user", "subscription", "coupon_code"]

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: CouponRedemption | None = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: CouponRedemption | None = None) -> bool:
        return False
