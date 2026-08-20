import uuid
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from partners.internal.services.subscription_service import InternalSubscriptionService
from subscriptions.models import InternalSubscription, SubscriptionStatus
from subscriptions.schemas import PeriodData, SubscriptionData
from subscriptions.service import SubscriptionService
from utils.exceptions import ActiveSubscriptionsLimitReached


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_active_subscriptions_for_user_empty(user: Any) -> None:
    result = await SubscriptionService.get_active_subscriptions_for_user(user)
    assert result == []


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_active_subscriptions_for_user_returns_active(
    user: Any, subscription: InternalSubscription, subscription_period: Any
) -> None:
    result = await SubscriptionService.get_active_subscriptions_for_user(user)
    assert len(result) == 1
    assert result[0].id == subscription.id


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_subscription_by_uuid_found(user: Any, subscription: InternalSubscription) -> None:
    result = await SubscriptionService.get_user_subscription_by_uuid(user, subscription.uuid)
    assert result is not None
    assert result.uuid == subscription.uuid


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_subscription_by_uuid_not_found(user: Any) -> None:
    result = await SubscriptionService.get_user_subscription_by_uuid(user, uuid.uuid4())
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_subscription_by_id_found(subscription: InternalSubscription) -> None:
    result = await SubscriptionService.get_subscription_by_id(subscription.id)
    assert result is not None
    assert result.id == subscription.id


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_subscription_by_id_not_found() -> None:
    result = await SubscriptionService.get_subscription_by_id(99999)
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_fetch_subscription_status_with_active_subscription(
    user: Any, subscription: InternalSubscription, subscription_period: Any
) -> None:
    result = await InternalSubscriptionService.fetch_subscription_status(user)
    assert result is not None
    assert result.status == subscription.status
    assert result.uuid == subscription.uuid
    assert result.is_churned is False


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_fetch_subscription_status_returns_none_when_no_subscriptions(user: Any) -> None:
    result = await InternalSubscriptionService.fetch_subscription_status(user)
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_fetch_subscription_status_with_paused_returns_churned(
    user: Any, subscription: InternalSubscription, subscription_period: Any
) -> None:
    await SubscriptionService.pause_subscription(subscription)
    result = await InternalSubscriptionService.fetch_subscription_status(user)
    assert result is not None
    assert result.is_churned is True
    assert result.status == SubscriptionStatus.PAUSED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_revoke_subscription(subscription: InternalSubscription, subscription_period: Any) -> None:
    await SubscriptionService.revoke_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.EXPIRED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_renew_subscription(subscription: InternalSubscription, subscription_period: Any) -> None:
    now = timezone.now()
    next_end = now + relativedelta(days=30)
    with patch("subscriptions.service.config", MagicMock(MAX_ACTIVE_SUBSCRIPTIONS_PER_USER=None)):
        result = await SubscriptionService.renew_subscription(subscription, now, next_end, "tx-2")
    assert result is not None
    assert result.transaction_id == "tx-2"
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.ACTIVE


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_most_recent_period_ends_at(subscription: InternalSubscription, subscription_period: Any) -> None:
    new_end = timezone.now() + relativedelta(days=7)
    await SubscriptionService.update_most_recent_period_ends_at(subscription, new_end)
    await subscription_period.arefresh_from_db()
    assert subscription_period.ends_at == new_end


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_existing_subscription_period_found(
    subscription: InternalSubscription, subscription_period: Any
) -> None:
    period = await subscription.periods.afirst()
    assert period is not None
    result = await SubscriptionService.get_existing_subscription_period(subscription, period.transaction_id)
    assert result is not None
    assert result.id == period.id


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_existing_subscription_period_not_found(subscription: InternalSubscription) -> None:
    result = await SubscriptionService.get_existing_subscription_period(subscription, "nonexistent-tx")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_trial_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.trial_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.TRIALING


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_grace_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.grace_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.GRACE_PERIOD


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_billing_retry_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.billing_retry_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.RETRY_PERIOD


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_hold_subscription(subscription: InternalSubscription, subscription_period: Any) -> None:
    expiry = timezone.now() + relativedelta(days=7)
    await SubscriptionService.hold_subscription(subscription, expiry)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.INACTIVE
    await subscription_period.arefresh_from_db()
    assert subscription_period.ends_at == expiry


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_resume_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.pause_subscription(subscription)
    with patch("subscriptions.service.config", MagicMock(MAX_ACTIVE_SUBSCRIPTIONS_PER_USER=None)):
        await SubscriptionService.resume_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.ACTIVE


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_check_subscription_limits_none_does_not_raise(user: Any) -> None:
    with patch("subscriptions.service.config", MagicMock(MAX_ACTIVE_SUBSCRIPTIONS_PER_USER=None)):
        await SubscriptionService.check_subscription_limits(user)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_check_subscription_limits_at_limit_raises(
    user: Any,
    subscription: InternalSubscription,
    subscription_period: Any,
) -> None:
    with patch("subscriptions.service.config", MagicMock(MAX_ACTIVE_SUBSCRIPTIONS_PER_USER=1)):
        with pytest.raises(ActiveSubscriptionsLimitReached):
            await SubscriptionService.check_subscription_limits(user)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_expire_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.expire_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.EXPIRED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_cancel_subscription_renewal(subscription: InternalSubscription) -> None:
    await SubscriptionService.cancel_subscription_renewal(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.RENEWAL_CANCELED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_pause_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.pause_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.PAUSED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_activate_subscription(user: Any, subscription: InternalSubscription) -> None:
    subscription.status = SubscriptionStatus.INACTIVE
    await subscription.asave()
    with patch.object(SubscriptionService, "check_subscription_limits", new_callable=AsyncMock):
        await SubscriptionService.activate_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.ACTIVE


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_deactivate_subscription(subscription: InternalSubscription) -> None:
    await SubscriptionService.deactivate_subscription(subscription)
    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.INACTIVE


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_subscription(user: Any, partner_internal: Any, patch_constance_limits: Any) -> None:
    with patch.object(InternalSubscriptionService, "check_subscription_limits", new_callable=AsyncMock):
        sub_data = SubscriptionData(user=user, partner=partner_internal, status=SubscriptionStatus.ACTIVE)
        now = timezone.now()
        period_data = PeriodData(starts_at=now, ends_at=now + relativedelta(days=30))
        result = await InternalSubscriptionService.create_subscription(sub_data, period_data)
    assert result.id is not None
    assert result.user_id == user.id
    assert type(result) == InternalSubscription
    period = await result.periods.afirst()
    assert period is not None
