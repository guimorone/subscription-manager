from typing import ClassVar

from django.db import models

from partners.models.partner import PartnerCode
from utils.models import BaseModel


class MinuTransaction(BaseModel):
    transaction_id = models.CharField(max_length=255, unique=True, db_index=True, verbose_name="Transaction ID")
    coupon_code = models.ForeignKey(
        "coupons.CouponCode",
        on_delete=models.CASCADE,
        related_name="minu_transactions",
        db_index=True,
        verbose_name="Coupon Code",
    )
    external_identity = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        verbose_name="External Identity",
        help_text="The partner's own identifier for the buyer, supplied when the code is activated.",
    )
    linked_at = models.DateTimeField(null=True, blank=True, verbose_name="Linked At")
    redeemed_at = models.DateTimeField(null=True, blank=True, verbose_name="Redeemed At")

    class Meta:
        verbose_name = f"{PartnerCode.MINU.label} Transaction"
        verbose_name_plural = f"{PartnerCode.MINU.label} Transactions"
        db_table = "partners_minu_transaction"
        ordering: ClassVar[list[str]] = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.transaction_id} - {self.coupon_code.code}"
