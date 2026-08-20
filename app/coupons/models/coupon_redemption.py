from django.contrib.auth import get_user_model
from django.db import models
from django_countries.fields import CountryField

from coupons.models.coupon_code import CouponCode
from subscriptions.models import Subscription
from utils.models import BaseModel

User = get_user_model()


class CouponRedemption(BaseModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="coupon_redemptions", db_index=True, verbose_name="User"
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="coupon_redemptions",
        db_index=True,
        verbose_name="Subscription",
    )
    coupon_code = models.ForeignKey(
        CouponCode, on_delete=models.CASCADE, related_name="redemptions", db_index=True, verbose_name="Coupon Code"
    )
    redeemed_at = models.DateTimeField(verbose_name="Redeemed At")
    country = CountryField(verbose_name="Country")
    zip_code = models.CharField(max_length=50, blank=True, verbose_name="ZIP/Postal Code")

    class Meta:
        verbose_name = "Coupon Redemption"
        verbose_name_plural = "Coupon Redemptions"
        db_table = "coupons_coupon_redemption"

    def __str__(self) -> str:
        return f"Redemption {self.id} - {self.coupon_code.code} by {self.user_id}"
