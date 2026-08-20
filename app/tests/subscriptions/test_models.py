import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from djmoney.money import Money

from partners.models import PartnerCode
from subscriptions.models import (
    AppleAppStoreSubscription,
    DigibleSubscription,
    GooglePlayStoreSubscription,
    InternalSubscription,
    MinuSubscription,
    PlayhubSubscription,
    RokuSubscription,
    SamsungGalaxyStoreSubscription,
    SamsungTvSubscription,
    StripeSubscription,
    Subscription,
    SubscriptionPeriod,
    SubscriptionStatus,
    VindiSubscription,
    VizioSubscription,
    WisterSubscription,
)


def test_get_active_statuses() -> None:
    assert SubscriptionStatus.get_active_statuses() == [
        SubscriptionStatus.ACTIVE,
        SubscriptionStatus.TRIALING,
        SubscriptionStatus.RENEWAL_CANCELED,
        SubscriptionStatus.GRACE_PERIOD,
    ]


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (SubscriptionStatus.ACTIVE, True),
        (SubscriptionStatus.TRIALING, True),
        (SubscriptionStatus.RENEWAL_CANCELED, True),
        (SubscriptionStatus.GRACE_PERIOD, True),
        (SubscriptionStatus.EXPIRED, False),
        (SubscriptionStatus.INACTIVE, False),
        (SubscriptionStatus.PAUSED, False),
    ],
)
def test_is_active(status: str, expected: bool) -> None:
    assert SubscriptionStatus.is_active(status) is expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (SubscriptionStatus.TRIALING, True),
        (SubscriptionStatus.ACTIVE, False),
    ],
)
def test_is_trial(status: str, expected: bool) -> None:
    assert SubscriptionStatus.is_trial(status) is expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (SubscriptionStatus.PAUSED, True),
        (SubscriptionStatus.ACTIVE, False),
    ],
)
def test_is_paused(status: str, expected: bool) -> None:
    assert SubscriptionStatus.is_paused(status) is expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (SubscriptionStatus.ACTIVE, True),
        (SubscriptionStatus.TRIALING, True),
        (SubscriptionStatus.RENEWAL_CANCELED, False),
        (SubscriptionStatus.EXPIRED, False),
        (SubscriptionStatus.INACTIVE, False),
        (SubscriptionStatus.PAUSED, False),
    ],
)
def test_is_auto_renewing(status: str, expected: bool) -> None:
    assert SubscriptionStatus.is_auto_renewing(status) is expected


@pytest.mark.django_db
def test_subscription_str(subscription: Subscription) -> None:
    subscription.id = 1
    assert f"Subscription 1 ({subscription.get_status_display()})" in str(subscription)


@pytest.mark.django_db
def test_subscription_kind(subscription: Subscription) -> None:
    assert subscription.kind == PartnerCode.INTERNAL


@pytest.mark.django_db
def test_subscription_properties_delegate_to_status(subscription: Subscription) -> None:
    subscription.status = SubscriptionStatus.ACTIVE
    assert subscription.is_active is True
    assert subscription.is_trial is False
    assert subscription.is_auto_renewing is True

    subscription.status = SubscriptionStatus.TRIALING
    assert subscription.is_active is True
    assert subscription.is_trial is True
    assert subscription.is_auto_renewing is True

    subscription.status = SubscriptionStatus.EXPIRED
    assert subscription.is_active is False
    assert subscription.is_trial is False
    assert subscription.is_auto_renewing is False


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("subscription_class", "field_name", "field_value", "expected_sku"),
    [
        (InternalSubscription, None, None, "Internal Subscription"),
        (AppleAppStoreSubscription, "product_id", "com.example.app", "com.example.app"),
        (DigibleSubscription, "product_id", "digible_product", "digible_product"),
        (GooglePlayStoreSubscription, "product_id", "google_product", "google_product"),
        (MinuSubscription, "product_id", "minu_product", "minu_product"),
        (PlayhubSubscription, "product_id", "playhub_product", "playhub_product"),
        (RokuSubscription, "product_id", "roku_product", "roku_product"),
        (SamsungGalaxyStoreSubscription, "product_id", "samsung_galaxy_product", "samsung_galaxy_product"),
        (SamsungTvSubscription, "item_id", "samsung_tv_item", "samsung_tv_item"),
        (StripeSubscription, "price_id", "price_123", "price_123"),
        (VindiSubscription, "plan_name", "vindi_plan", "vindi_plan"),
        (VizioSubscription, "plan_code", "vizio_plan", "vizio_plan"),
        (WisterSubscription, "product_type", "wister_type", "wister_type"),
    ],
)
def test_subscription_sku(
    subscription_class: type, field_name: str | None, field_value: str | None, expected_sku: str
) -> None:
    if field_name:
        sub = subscription_class(**{field_name: field_value})
    else:
        sub = subscription_class()
    assert sub.sku == expected_sku


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("subscription_class", "expected_partner_code"),
    [
        (InternalSubscription, PartnerCode.INTERNAL),
        (AppleAppStoreSubscription, PartnerCode.APPLE_APP_STORE),
        (DigibleSubscription, PartnerCode.DIGIBLE),
        (GooglePlayStoreSubscription, PartnerCode.GOOGLE_PLAY_STORE),
        (MinuSubscription, PartnerCode.MINU),
        (PlayhubSubscription, PartnerCode.PLAYHUB),
        (RokuSubscription, PartnerCode.ROKU),
        (SamsungGalaxyStoreSubscription, PartnerCode.SAMSUNG_GALAXY_STORE),
        (SamsungTvSubscription, PartnerCode.SAMSUNG_TV),
        (StripeSubscription, PartnerCode.STRIPE),
        (VindiSubscription, PartnerCode.VINDI),
        (VizioSubscription, PartnerCode.VIZIO),
        (WisterSubscription, PartnerCode.WISTER),
    ],
)
def test_get_expected_partner_code(subscription_class: type, expected_partner_code: str) -> None:
    sub = subscription_class()
    assert sub.get_expected_partner_code() == expected_partner_code


@pytest.mark.django_db
def test_current_period_with_period(subscription: Subscription, subscription_period: SubscriptionPeriod) -> None:
    assert subscription.current_period == subscription_period


@pytest.mark.django_db
def test_current_period_without_period(subscription: Subscription) -> None:
    subscription.periods.all().delete()
    assert subscription.current_period is None


@pytest.mark.django_db
def test_expires_at_with_period(subscription: Subscription, subscription_period: SubscriptionPeriod) -> None:
    assert subscription.expires_at == subscription_period.ends_at


@pytest.mark.django_db
def test_expires_at_without_period(subscription: Subscription) -> None:
    subscription.periods.all().delete()
    assert subscription.expires_at is None


@pytest.mark.django_db
def test_starts_at_with_period(subscription: Subscription, subscription_period: SubscriptionPeriod) -> None:
    assert subscription.starts_at == subscription_period.starts_at


@pytest.mark.django_db
def test_starts_at_without_period(subscription: Subscription) -> None:
    subscription.periods.all().delete()
    assert subscription.starts_at is None


@pytest.mark.django_db
def test_allows_premium_access_active_within_period(
    subscription: Subscription, subscription_period: SubscriptionPeriod
) -> None:
    subscription.status = SubscriptionStatus.ACTIVE
    now = timezone.now()
    subscription_period.starts_at = now - relativedelta(hours=1)
    subscription_period.ends_at = now + relativedelta(hours=1)
    subscription_period.save()
    assert subscription.allows_premium_access is True


@pytest.mark.django_db
def test_allows_premium_access_active_before_period(
    subscription: Subscription, subscription_period: SubscriptionPeriod
) -> None:
    subscription.status = SubscriptionStatus.ACTIVE
    now = timezone.now()
    subscription_period.starts_at = now + relativedelta(hours=1)
    subscription_period.ends_at = now + relativedelta(hours=2)
    subscription_period.save()
    assert subscription.allows_premium_access is False


@pytest.mark.django_db
def test_allows_premium_access_active_after_period(
    subscription: Subscription, subscription_period: SubscriptionPeriod
) -> None:
    subscription.status = SubscriptionStatus.ACTIVE
    now = timezone.now()
    subscription_period.starts_at = now - relativedelta(hours=2)
    subscription_period.ends_at = now - relativedelta(hours=1)
    subscription_period.save()
    assert subscription.allows_premium_access is False


@pytest.mark.django_db
def test_allows_premium_access_inactive(subscription: Subscription, subscription_period: SubscriptionPeriod) -> None:
    subscription.status = SubscriptionStatus.INACTIVE
    subscription.save()
    assert subscription.allows_premium_access is False


@pytest.mark.django_db
def test_allows_premium_access_no_period(subscription: Subscription) -> None:
    subscription.status = SubscriptionStatus.ACTIVE
    subscription.periods.all().delete()
    subscription.save()
    assert subscription.allows_premium_access is False


@pytest.mark.django_db
def test_create_new_period(subscription: Subscription) -> None:
    now = timezone.now()
    starts_at = now
    ends_at = now + relativedelta(days=30)

    period = subscription.create_new_period(
        period_starts_at=starts_at,
        period_ends_at=ends_at,
        transaction_id="txn_123",
        amount=Money(9.99, "USD"),
    )

    assert period.subscription == subscription
    assert period.starts_at == starts_at
    assert period.ends_at == ends_at
    assert period.transaction_id == "txn_123"
    assert period.amount == Money(9.99, "USD")
    assert SubscriptionPeriod.objects.filter(id=period.id).exists()
