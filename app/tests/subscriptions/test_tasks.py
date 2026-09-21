from typing import Any
from unittest.mock import patch

import pytest
from asgiref.sync import sync_to_async
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from partners.models import InternalPartner
from subscriptions.models import InternalSubscription, SubscriptionPeriod, SubscriptionStatus
from subscriptions.service import SubscriptionService
from subscriptions.tasks import expire_ended_subscriptions
from users.models import User
from utils.exceptions import ActiveSubscriptionsLimitReached

pytestmark = pytest.mark.django_db


def _subscription_with_period(user: User, partner: InternalPartner, ends_at_offset_hours: int) -> InternalSubscription:
    subscription = InternalSubscription.objects.create(user=user, partner=partner, status=SubscriptionStatus.ACTIVE)
    now = timezone.now()
    SubscriptionPeriod.objects.create(
        subscription=subscription,
        starts_at=now - relativedelta(days=30),
        ends_at=now + relativedelta(hours=ends_at_offset_hours),
    )

    return subscription


def test_expires_only_subscriptions_whose_period_ended(user: User, partner_internal: InternalPartner) -> None:
    ended = _subscription_with_period(user, partner_internal, -48)
    still_running = _subscription_with_period(user, partner_internal, 1)

    assert expire_ended_subscriptions() == 1

    ended.refresh_from_db()
    still_running.refresh_from_db()
    assert ended.status == SubscriptionStatus.EXPIRED
    assert still_running.status == SubscriptionStatus.ACTIVE


def test_is_idempotent(user: User, partner_internal: InternalPartner) -> None:
    _subscription_with_period(user, partner_internal, -48)

    assert expire_ended_subscriptions() == 1
    assert expire_ended_subscriptions() == 0


def test_ignores_already_inactive_subscriptions(user: User, partner_internal: InternalPartner) -> None:
    subscription = _subscription_with_period(user, partner_internal, -48)
    subscription.status = SubscriptionStatus.INACTIVE
    subscription.save()

    assert expire_ended_subscriptions() == 0


def test_a_period_inside_the_lag_is_left_alone(user: User, partner_internal: InternalPartner) -> None:
    recently_ended = _subscription_with_period(user, partner_internal, -1)

    assert expire_ended_subscriptions() == 0

    recently_ended.refresh_from_db()
    assert recently_ended.status == SubscriptionStatus.ACTIVE


@pytest.mark.parametrize("status", [SubscriptionStatus.GRACE_PERIOD, SubscriptionStatus.RETRY_PERIOD])
def test_a_dunning_subscription_is_left_to_the_partner(
    user: User, partner_internal: InternalPartner, status: str
) -> None:
    subscription = _subscription_with_period(user, partner_internal, -48)
    subscription.status = status
    subscription.save()

    assert expire_ended_subscriptions() == 0

    subscription.refresh_from_db()
    assert subscription.status == status


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
@patch("subscriptions.service.config")
async def test_check_subscription_limits_accepts_a_user_id(
    mock_config: Any, user: User, partner_internal: InternalPartner
) -> None:
    mock_config.MAX_ACTIVE_SUBSCRIPTIONS_PER_USER = 1

    await SubscriptionService.check_subscription_limits(user.id)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
@patch("subscriptions.service.config")
async def test_check_subscription_limits_raises_for_a_user_id_at_the_limit(
    mock_config: Any, user: User, partner_internal: InternalPartner
) -> None:
    mock_config.MAX_ACTIVE_SUBSCRIPTIONS_PER_USER = 1
    await sync_to_async(_subscription_with_period)(user, partner_internal, 1)

    with pytest.raises(ActiveSubscriptionsLimitReached):
        await SubscriptionService.check_subscription_limits(user.id)
