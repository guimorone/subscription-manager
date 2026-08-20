from typing import ClassVar

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from coupons.models.coupon_campaing import CouponCampaing
from utils.models import BaseModel


class CouponCode(BaseModel):
    code = models.CharField(max_length=50, unique=True, verbose_name="Code")
    campaing = models.ForeignKey(
        CouponCampaing, on_delete=models.CASCADE, related_name="codes", db_index=True, verbose_name="Campaing"
    )
    current_redemptions = models.PositiveBigIntegerField(default=0, verbose_name="Current Redemptions")
    max_redemptions = models.PositiveBigIntegerField(default=1, verbose_name="Max Redemptions")
    start_date = models.DateTimeField(verbose_name="Start Date")
    expiration_date = models.DateTimeField(verbose_name="Expiration Date")

    class Meta:
        verbose_name = "Coupon Code"
        verbose_name_plural = "Coupon Codes"
        db_table = "coupons_coupon_code"
        ordering: ClassVar[list[str]] = ["-expiration_date"]

    def __str__(self) -> str:
        return self.code

    @property
    def can_redeem(self) -> bool:
        if self.start_date is None or self.expiration_date is None:
            return False

        now = timezone.now()
        if now < self.start_date or now > self.expiration_date:
            return False

        return self.current_redemptions < self.max_redemptions

    def clean(self) -> None:
        super().clean()
        if self.start_date and self.expiration_date and self.start_date > self.expiration_date:
            raise ValidationError({"expiration_date": "Expiration date must be greater than or equal to start date."})
