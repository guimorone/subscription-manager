import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from partners.apple_app_store.services.subscription_service import AppleAppStoreSubscriptionService
from partners.digible.services.subscription_service import DigibleSubscriptionService
from partners.google_play_store.services.subscription_service import GooglePlayStoreSubscriptionService
from partners.internal.services.subscription_service import InternalSubscriptionService
from partners.minu.services.subscription_service import MinuSubscriptionService
from partners.playhub.services.subscription_service import PlayhubSubscriptionService
from partners.roku.services.subscription_service import RokuSubscriptionService
from partners.samsung_galaxy_store.services.subscription_service import SamsungGalaxyStoreSubscriptionService
from partners.samsung_tv.services.subscription_service import SamsungTvSubscriptionService
from partners.stripe.services.subscription_service import StripeSubscriptionService
from partners.vindi.services.subscription_service import VindiSubscriptionService
from partners.vizio.services.subscription_service import VizioSubscriptionService
from partners.wister.services.subscription_service import WisterSubscriptionService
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
    SubscriptionStatus,
    VindiSubscription,
    VizioSubscription,
    WisterSubscription,
)


@pytest.fixture
def partner_obj(request):
    """
    Indirect fixture to provide a partner instance from a fixture name.
    This runs in sync context before the async loop starts, avoiding SynchronousOnlyOperation.
    """
    return request.getfixturevalue(request.param)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "partner_obj, service_class, model_class, extra_fields",
    [
        (
            "partner_apple",
            AppleAppStoreSubscriptionService,
            AppleAppStoreSubscription,
            {
                "original_transaction_id": "ot1",
                "app_store_subscription_status": "active",
                "bundle_id": "b1",
                "product_id": "p1",
            },
        ),
        (
            "partner_digible",
            DigibleSubscriptionService,
            DigibleSubscription,
            {"phone_carrier": "c1", "phone_number": "+5511999999999", "product_id": "p1"},
        ),
        (
            "partner_google",
            GooglePlayStoreSubscriptionService,
            GooglePlayStoreSubscription,
            {"package_name": "pkg1", "product_id": "p1", "purchase_token": "token1"},
        ),
        ("partner_internal", InternalSubscriptionService, InternalSubscription, {}),
        (
            "partner_minu",
            MinuSubscriptionService,
            MinuSubscription,
            {"user_identity": "id1", "product_id": "p1"},
        ),
        (
            "partner_playhub",
            PlayhubSubscriptionService,
            PlayhubSubscription,
            {"customer_code": "c1", "product_id": "p1"},
        ),
        (
            "partner_roku",
            RokuSubscriptionService,
            RokuSubscription,
            {"original_transaction_id": "ot1", "customer_id": "c1", "product_id": "p1", "channel_id": "ch1"},
        ),
        (
            "partner_samsung_galaxy",
            SamsungGalaxyStoreSubscriptionService,
            SamsungGalaxyStoreSubscription,
            {"subscription_id": "s1", "product_id": "p1"},
        ),
        (
            "partner_samsung_tv",
            SamsungTvSubscriptionService,
            SamsungTvSubscription,
            {"subscription_id": "s1", "item_id": "i1"},
        ),
        (
            "partner_stripe",
            StripeSubscriptionService,
            StripeSubscription,
            {"subscription_id": "s1", "stripe_subscription_status": "active", "price_id": "p1"},
        ),
        (
            "partner_vindi",
            VindiSubscriptionService,
            VindiSubscription,
            {"subscription_id": 1, "customer_id": 1, "plan_name": "p1", "gateway_token": "gt1"},
        ),
        (
            "partner_vizio",
            VizioSubscriptionService,
            VizioSubscription,
            {"subscription_id": "s1", "customer_id": "c1", "plan_code": "p1"},
        ),
        (
            "partner_wister",
            WisterSubscriptionService,
            WisterSubscription,
            {"subscription_id": "s1", "product_type": "pt1", "carrier_name": "cn1"},
        ),
    ],
    indirect=["partner_obj"],
)
async def test_subscription_service_get_active_subscriptions(
    user, partner_obj, service_class, model_class, extra_fields
) -> None:
    sub = model_class(user=user, partner=partner_obj, status=SubscriptionStatus.ACTIVE, **extra_fields)
    await sub.asave()

    now = timezone.now()
    await sub.acreate_new_period(period_starts_at=now, period_ends_at=now + relativedelta(days=30))

    result = await service_class.get_active_subscriptions_for_user(user)
    assert len(result) == 1
    assert type(result[0]) == model_class
