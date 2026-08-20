from typing import ClassVar

from django.contrib import admin

from coupons.inlines import CouponRedemptionInline
from coupons.models import CouponCode
from utils.admin import BaseAdmin


@admin.register(CouponCode)
class CouponCodeAdmin(BaseAdmin):
    inlines: ClassVar[list[type]] = [CouponRedemptionInline]
    list_display = (
        "id",
        "code",
        "campaing",
        "start_date",
        "expiration_date",
        "current_redemptions",
        "max_redemptions",
        "can_redeem",
    )
    list_filter = ("campaing__region", "campaing__partner__code")
    search_fields = ("code", "campaing__name")
    autocomplete_fields: ClassVar[list[str]] = ["campaing"]

    def can_redeem(self, obj: CouponCode | None) -> bool:
        if obj is None:
            return False

        return obj.can_redeem

    can_redeem.boolean = True
    can_redeem.short_description = "Can Redeem"
