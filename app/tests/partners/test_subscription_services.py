from typing import Any

import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from partners.internal.services.subscription_service import InternalSubscriptionService
from partners.stripe.services.subscription_service import StripeSubscriptionService
from subscriptions.models import InternalSubscription, StripeSubscription, SubscriptionStatus


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_internal_subscription_service_returns_internal_subscriptions(user: Any, partner_internal: Any) -> None:
    sub = InternalSubscription(
        user=user,
        partner=partner_internal,
        status=SubscriptionStatus.ACTIVE,
    )
    await sub.asave()
    now = timezone.now()
    await sub.acreate_new_period(period_starts_at=now, period_ends_at=now + relativedelta(days=30))
    result = await InternalSubscriptionService.get_active_subscriptions_for_user(user)
    assert len(result) == 1
    assert type(result[0]) == InternalSubscription


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_stripe_subscription_service_returns_stripe_subscriptions(user: Any, partner_stripe: Any) -> None:
    sub = StripeSubscription(
        user=user,
        partner=partner_stripe,
        status=SubscriptionStatus.ACTIVE,
        subscription_id="sub_xxx",
        stripe_subscription_status="active",
        price_id="price_xxx",
    )
    await sub.asave()
    now = timezone.now()
    await sub.acreate_new_period(period_starts_at=now, period_ends_at=now + relativedelta(days=30))
    result = await StripeSubscriptionService.get_active_subscriptions_for_user(user)
    assert len(result) == 1
    assert type(result[0]) == StripeSubscription
