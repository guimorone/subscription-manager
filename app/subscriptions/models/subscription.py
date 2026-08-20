import uuid
from datetime import datetime
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone
from djmoney.money import Money
from phonenumber_field.modelfields import PhoneNumberField

from partners.models import Partner, PartnerCode
from subscriptions.models.subscription_period import SubscriptionPeriod, SubscriptionPeriodType
from utils.models import BasePolymorphicModel

User = get_user_model()


class SubscriptionStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    EXPIRED = "expired", "Expired"
    TRIALING = "trialing", "Trialing"
    INACTIVE = "inactive", "Inactive"
    UNMAPPED = "unmapped", "Unmapped"
    RENEWAL_CANCELED = "renewal_canceled", "Renewal Canceled"
    GRACE_PERIOD = "grace_period", "Grace Period"
    RETRY_PERIOD = "retry_period", "Retry Period"
    PAUSED = "paused", "Paused"

    @classmethod
    def get_active_statuses(cls) -> list[str]:
        return [cls.ACTIVE, cls.TRIALING, cls.RENEWAL_CANCELED, cls.GRACE_PERIOD]

    @classmethod
    def is_active(cls, status: str) -> bool:
        return status in cls.get_active_statuses()

    @classmethod
    def is_trial(cls, status: str) -> bool:
        return status == cls.TRIALING

    @classmethod
    def is_paused(cls, status: str) -> bool:
        return status == cls.PAUSED

    @classmethod
    def is_auto_renewing(cls, status: str) -> bool:
        return status not in {cls.RENEWAL_CANCELED, cls.EXPIRED, cls.INACTIVE, cls.PAUSED}


class Subscription(BasePolymorphicModel):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name="UUID")
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="subscriptions", db_index=True, verbose_name="User"
    )
    partner = models.ForeignKey(
        Partner, on_delete=models.CASCADE, related_name="subscriptions", db_index=True, verbose_name="Partner"
    )
    status = models.CharField(
        max_length=50,
        choices=SubscriptionStatus.choices,
        default=SubscriptionStatus.ACTIVE,
        db_index=True,
        verbose_name="Status",
    )

    class Meta:
        verbose_name = "Subscription"
        verbose_name_plural = "Subscriptions"
        db_table = "subscriptions_subscription"
        ordering: ClassVar[list[str]] = ["-created_at"]

    def __str__(self) -> str:
        try:
            kind_str = f" - {PartnerCode(self.kind).label}"
        except AttributeError, ValueError:
            kind_str = ""

        return f"Subscription {self.id} ({self.get_status_display()}){kind_str}"

    def get_expected_partner_code(self) -> str | None:
        class_name_to_code = {
            "InternalSubscription": PartnerCode.INTERNAL,
            "AppleAppStoreSubscription": PartnerCode.APPLE_APP_STORE,
            "DigibleSubscription": PartnerCode.DIGIBLE,
            "GooglePlayStoreSubscription": PartnerCode.GOOGLE_PLAY_STORE,
            "MinuSubscription": PartnerCode.MINU,
            "PlayhubSubscription": PartnerCode.PLAYHUB,
            "RokuSubscription": PartnerCode.ROKU,
            "SamsungGalaxyStoreSubscription": PartnerCode.SAMSUNG_GALAXY_STORE,
            "SamsungTvSubscription": PartnerCode.SAMSUNG_TV,
            "StripeSubscription": PartnerCode.STRIPE,
            "VindiSubscription": PartnerCode.VINDI,
            "VizioSubscription": PartnerCode.VIZIO,
            "WisterSubscription": PartnerCode.WISTER,
        }
        return class_name_to_code.get(self.__class__.__name__)

    @property
    def kind(self) -> str:
        return self.partner.code

    @property
    def is_active(self) -> bool:
        return SubscriptionStatus.is_active(self.status)

    @property
    def is_trial(self) -> bool:
        return SubscriptionStatus.is_trial(self.status)

    @property
    def is_auto_renewing(self) -> bool:
        return SubscriptionStatus.is_auto_renewing(self.status)

    @property
    def current_period(self) -> SubscriptionPeriod | None:
        return self.periods.first()

    async def acurrent_period(self) -> SubscriptionPeriod | None:
        return await self.periods.afirst()

    @property
    def expires_at(self) -> datetime | None:
        if period := self.current_period:
            return period.ends_at

        return None

    async def aexpires_at(self) -> datetime | None:
        if period := await self.acurrent_period():
            return period.ends_at

        return None

    @property
    def starts_at(self) -> datetime | None:
        if period := self.current_period:
            return period.starts_at

        return None

    async def astarts_at(self) -> datetime | None:
        if period := await self.acurrent_period():
            return period.starts_at

        return None

    @property
    def allows_premium_access(self) -> bool:
        if not self.is_active:
            return False

        if period := self.current_period:
            return period.starts_at <= timezone.now() < period.ends_at

        return False

    async def aallows_premium_access(self) -> bool:
        if not self.is_active:
            return False

        if period := await self.acurrent_period():
            return period.starts_at <= timezone.now() < period.ends_at

        return False

    @property
    def sku(self) -> str:
        # NOTE: This has to be implemented for each partner
        return "Internal Subscription"

    def _build_period(
        self,
        period_starts_at: datetime,
        period_ends_at: datetime,
        transaction_id: str | None = None,
        amount: Money | None = None,
    ) -> SubscriptionPeriod:
        return SubscriptionPeriod(
            subscription=self,
            starts_at=period_starts_at,
            ends_at=period_ends_at,
            generated_for=(
                SubscriptionPeriodType.TRIAL_PERIOD if self.is_trial else SubscriptionPeriodType.REGULAR_PERIOD
            ),
            transaction_id=transaction_id,
            amount=amount,
        )

    def create_new_period(
        self,
        period_starts_at: datetime,
        period_ends_at: datetime,
        transaction_id: str | None = None,
        amount: Money | None = None,
    ) -> SubscriptionPeriod:
        period = self._build_period(period_starts_at, period_ends_at, transaction_id, amount)
        period.save()

        return period

    async def acreate_new_period(
        self,
        period_starts_at: datetime,
        period_ends_at: datetime,
        transaction_id: str | None = None,
        amount: Money | None = None,
    ) -> SubscriptionPeriod:
        period = self._build_period(period_starts_at, period_ends_at, transaction_id, amount)
        await period.asave()

        return period


class InternalSubscription(Subscription):
    class Meta:
        verbose_name = f"{PartnerCode.INTERNAL.label} Subscription"
        verbose_name_plural = f"{PartnerCode.INTERNAL.label} Subscriptions"


class AppleAppStoreSubscription(Subscription):
    original_transaction_id = models.CharField(max_length=255, verbose_name="Original Transaction ID")
    app_store_subscription_status = models.CharField(max_length=100, verbose_name="App Store Subscription Status")
    bundle_id = models.CharField(max_length=255, verbose_name="Bundle ID")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")

    class Meta:
        verbose_name = f"{PartnerCode.APPLE_APP_STORE.label} Subscription"
        verbose_name_plural = f"{PartnerCode.APPLE_APP_STORE.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class DigibleSubscription(Subscription):
    phone_carrier = models.CharField(max_length=30, verbose_name="Phone Carrier")
    phone_number = PhoneNumberField(db_index=True, verbose_name="Phone Number")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")

    class Meta:
        verbose_name = f"{PartnerCode.DIGIBLE.label} Subscription"
        verbose_name_plural = f"{PartnerCode.DIGIBLE.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class GoogleSubscriptionStatus(models.TextChoices):
    ACTIVE = "SUBSCRIPTION_STATE_ACTIVE"
    EXPIRED = "SUBSCRIPTION_STATE_EXPIRED"
    GRACE_PERIOD = "SUBSCRIPTION_STATE_IN_GRACE_PERIOD"
    RENEWAL_CANCELED = "SUBSCRIPTION_STATE_CANCELED"
    PAUSED = "SUBSCRIPTION_STATE_PAUSED"
    ON_HOLD = "SUBSCRIPTION_STATE_ON_HOLD"
    UNMAPPED = "SUBSCRIPTION_STATE_UNSPECIFIED"


class GooglePlayStoreSubscription(Subscription):
    package_name = models.CharField(max_length=255, verbose_name="Package Name")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")
    purchase_token = models.TextField(verbose_name="Purchase Token")
    google_play_subscription_status = models.CharField(
        max_length=50,
        choices=GoogleSubscriptionStatus.choices,
        default=GoogleSubscriptionStatus.UNMAPPED,
        verbose_name="Google Play Subscription Status",
    )

    class Meta:
        verbose_name = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Subscription"
        verbose_name_plural = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class MinuSubscription(Subscription):
    user_identity = models.CharField(max_length=50, verbose_name="User Identity")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")

    class Meta:
        verbose_name = f"{PartnerCode.MINU.label} Subscription"
        verbose_name_plural = f"{PartnerCode.MINU.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class PlayhubSubscription(Subscription):
    customer_code = models.CharField(max_length=50, verbose_name="Customer Code")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")

    class Meta:
        verbose_name = f"{PartnerCode.PLAYHUB.label} Subscription"
        verbose_name_plural = f"{PartnerCode.PLAYHUB.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class RokuSubscription(Subscription):
    original_transaction_id = models.CharField(max_length=255, verbose_name="Original Transaction ID")
    customer_id = models.CharField(max_length=255, verbose_name="Customer ID")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")
    channel_id = models.CharField(max_length=50, verbose_name="Channel ID")

    class Meta:
        verbose_name = f"{PartnerCode.ROKU.label} Subscription"
        verbose_name_plural = f"{PartnerCode.ROKU.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class SamsungGalaxyStoreSubscription(Subscription):
    subscription_id = models.CharField(max_length=255, verbose_name="Subscription ID")
    product_id = models.CharField(max_length=255, verbose_name="Product ID")

    class Meta:
        verbose_name = f"{PartnerCode.SAMSUNG_GALAXY_STORE.label} Subscription"
        verbose_name_plural = f"{PartnerCode.SAMSUNG_GALAXY_STORE.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_id


class SamsungTvSubscription(Subscription):
    subscription_id = models.CharField(max_length=255, verbose_name="Subscription ID")
    item_id = models.CharField(max_length=255, verbose_name="Item ID")

    class Meta:
        verbose_name = f"{PartnerCode.SAMSUNG_TV.label} Subscription"
        verbose_name_plural = f"{PartnerCode.SAMSUNG_TV.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.item_id


class StripeSubscription(Subscription):
    subscription_id = models.CharField(max_length=255, verbose_name="Subscription ID")
    stripe_subscription_status = models.CharField(max_length=50, verbose_name="Stripe Subscription Status")
    price_id = models.CharField(max_length=50, verbose_name="Price ID")

    class Meta:
        verbose_name = f"{PartnerCode.STRIPE.label} Subscription"
        verbose_name_plural = f"{PartnerCode.STRIPE.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.price_id


class VindiSubscription(Subscription):
    subscription_id = models.BigIntegerField(verbose_name="Subscription ID")
    customer_id = models.BigIntegerField(verbose_name="Customer ID")
    plan_name = models.CharField(max_length=255, verbose_name="Plan Name")
    gateway_token = models.CharField(max_length=255, verbose_name="Gateway Token")

    class Meta:
        verbose_name = f"{PartnerCode.VINDI.label} Subscription"
        verbose_name_plural = f"{PartnerCode.VINDI.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.plan_name


class VizioSubscription(Subscription):
    subscription_id = models.CharField(max_length=255, verbose_name="Subscription ID")
    customer_id = models.CharField(max_length=255, verbose_name="Customer ID")
    plan_code = models.CharField(max_length=100, verbose_name="Plan Code")

    class Meta:
        verbose_name = f"{PartnerCode.VIZIO.label} Subscription"
        verbose_name_plural = f"{PartnerCode.VIZIO.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.plan_code


class WisterSubscription(Subscription):
    subscription_id = models.CharField(max_length=50, verbose_name="Subscription ID")
    product_type = models.CharField(max_length=50, verbose_name="Product Type")
    carrier_name = models.CharField(max_length=50, verbose_name="Carrier Name")

    class Meta:
        verbose_name = f"{PartnerCode.WISTER.label} Subscription"
        verbose_name_plural = f"{PartnerCode.WISTER.label} Subscriptions"

    @property
    def sku(self) -> str:
        return self.product_type
