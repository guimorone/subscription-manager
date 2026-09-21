from typing import ClassVar

from django.db import models

from partners.models import Partner, PartnerCode
from territories.models import Region
from utils.models import BasePolymorphicModel

COUPON_CAMPAING_PARTNERS = [PartnerCode.INTERNAL, PartnerCode.MINU, PartnerCode.STRIPE]


class CouponCampaing(BasePolymorphicModel):
    name = models.CharField(max_length=50, verbose_name="Name")
    region = models.ForeignKey(
        Region,
        on_delete=models.CASCADE,
        related_name="campaings",
        db_index=True,
        blank=True,
        null=True,
        verbose_name="Region",
        help_text="Leave empty for a campaign that any country may redeem.",
    )
    partner = models.ForeignKey(
        Partner,
        on_delete=models.CASCADE,
        related_name="campaings",
        verbose_name="Partner",
        limit_choices_to={"code__in": COUPON_CAMPAING_PARTNERS},
    )
    duration_in_days = models.PositiveIntegerField(verbose_name="Duration in Days")

    class Meta:
        verbose_name = "Coupon Campaing"
        verbose_name_plural = "Coupon Campaings"
        db_table = "coupons_coupon_campaing"
        unique_together: ClassVar[list[list[str]]] = [["name", "partner"]]

    def __str__(self) -> str:
        return f"{self.name} Campaing for {self.partner.name} in {self.region}"

    @property
    def kind(self) -> str:
        return self.partner.code

    def get_expected_partner_code(self) -> str | None:
        class_name_to_code = {
            "InternalCouponCampaing": PartnerCode.INTERNAL,
            "MinuCouponCampaing": PartnerCode.MINU,
            "StripeCouponCampaing": PartnerCode.STRIPE,
        }
        return class_name_to_code.get(self.__class__.__name__)


class InternalCouponCampaing(CouponCampaing):
    class Meta:
        verbose_name = f"{PartnerCode.INTERNAL.label} Coupon Campaing"
        verbose_name_plural = f"{PartnerCode.INTERNAL.label} Coupon Campaings"


class MinuCouponCampaing(CouponCampaing):
    class Meta:
        verbose_name = f"{PartnerCode.MINU.label} Coupon Campaing"
        verbose_name_plural = f"{PartnerCode.MINU.label} Coupon Campaings"


class StripeCouponCampaing(CouponCampaing):
    price_id = models.CharField(max_length=128, verbose_name="Price ID")

    class Meta:
        verbose_name = f"{PartnerCode.STRIPE.label} Coupon Campaing"
        verbose_name_plural = f"{PartnerCode.STRIPE.label} Coupon Campaings"
