from decimal import Decimal
from typing import ClassVar

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from djmoney.models.fields import MoneyField

from utils.models import BaseModel


class SubscriptionPeriodType(models.TextChoices):
    TRIAL_PERIOD = "trial_period", "Trial Period"
    REGULAR_PERIOD = "regular_period", "Regular Period"


class SubscriptionPeriod(BaseModel):
    subscription = models.ForeignKey(
        "Subscription", on_delete=models.CASCADE, related_name="periods", db_index=True, verbose_name="Subscription"
    )
    starts_at = models.DateTimeField(verbose_name="Starts At")
    ends_at = models.DateTimeField(verbose_name="Ends At")
    generated_for = models.CharField(
        max_length=50,
        choices=SubscriptionPeriodType.choices,
        default=SubscriptionPeriodType.REGULAR_PERIOD,
        verbose_name="Generated For",
    )
    transaction_id = models.CharField(
        max_length=255, null=True, blank=True, unique=True, db_index=True, verbose_name="Transaction ID"
    )
    amount = MoneyField(
        max_digits=14, decimal_places=2, default_currency=None, null=True, blank=True, verbose_name="Amount"
    )

    class Meta:
        verbose_name = "Subscription Period"
        verbose_name_plural = "Subscription Periods"
        db_table = "subscriptions_subscription_period"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(starts_at__lte=models.F("ends_at")), name="subscription_period_valid_date_range"
            ),
        ]
        ordering: ClassVar[list[str]] = ["-ends_at"]

    def clean(self) -> None:
        super().clean()
        if self.starts_at and self.ends_at and self.starts_at > self.ends_at:
            raise ValidationError({"ends_at": "End date must be greater than or equal to start date."})

    def __str__(self) -> str:
        return f"Period {self.id} for Subscription {self.subscription.id} ({self.get_generated_for_display()})"

    @property
    def amount_value(self) -> Decimal | None:
        return self.amount.amount if self.amount else None

    @property
    def currency_code(self) -> str | None:
        return self.amount.currency.code if self.amount else None
