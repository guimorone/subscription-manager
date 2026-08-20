from typing import ClassVar

from coupons.models import CouponCode, CouponRedemption
from utils.inlines import BaseStackedInline, BaseTabularInline


class CouponCodeInline(BaseTabularInline):
    model = CouponCode
    fields = ("code", "start_date", "expiration_date", "current_redemptions", "max_redemptions")
    ordering: ClassVar[list[str]] = ["-expiration_date"]


class CouponRedemptionInline(BaseStackedInline):
    model = CouponRedemption
    fields = ("redeemed_at", "user", "subscription", "country")
    ordering: ClassVar[list[str]] = ["-redeemed_at"]
    autocomplete_fields: ClassVar[list[str]] = ["user", "subscription"]
