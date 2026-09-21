from datetime import datetime
from typing import cast
from uuid import UUID

import structlog
from asgiref.sync import sync_to_async
from constance import config
from django.db.models import Q
from django.utils import timezone
from djmoney.money import Money

from subscriptions.models import Subscription, SubscriptionPeriod, SubscriptionStatus
from subscriptions.schemas import PeriodData, SubscriptionData, SubscriptionStatusResponse
from users.models import User
from utils.exceptions import ActiveSubscriptionsLimitReached, AlreadySubscribed

logger = structlog.get_logger(__name__)


class SubscriptionService[SubscriptionType: Subscription]:
    model: type[SubscriptionType] = cast(type[SubscriptionType], Subscription)

    @classmethod
    async def get_active_subscriptions_for_user(cls, user: User | int) -> list[SubscriptionType]:
        subscriptions = (
            cls.model.objects.filter(user=user, status__in=SubscriptionStatus.get_active_statuses())
            .select_related("partner")
            .prefetch_related("periods")
            .filter(Q(periods__ends_at__gt=timezone.now()) | Q(periods__isnull=True))
            .order_by("-periods__ends_at")
            .distinct()
        )

        return [subscription async for subscription in subscriptions]

    @classmethod
    async def get_paused_subscriptions_for_user(cls, user: User) -> list[SubscriptionType]:
        subscriptions = (
            cls.model.objects.filter(user=user, status=SubscriptionStatus.PAUSED)
            .select_related("partner")
            .prefetch_related("periods")
            .filter(Q(periods__ends_at__gt=timezone.now()) | Q(periods__isnull=True))
            .order_by("-periods__ends_at")
            .distinct()
        )

        return [subscription async for subscription in subscriptions]

    @classmethod
    async def get_user_subscription_by_uuid(cls, user: User, uuid: UUID) -> SubscriptionType | None:
        try:
            return await cls.model.objects.select_related("partner").aget(uuid=uuid, user=user)
        except cls.model.DoesNotExist:
            return None

    @classmethod
    async def get_subscription_by_id(cls, subscription_id: int) -> SubscriptionType | None:
        try:
            return await cls.model.objects.select_related("partner").aget(id=subscription_id)
        except cls.model.DoesNotExist:
            return None

    @staticmethod
    async def assert_not_subscribed(user: User | int) -> None:
        """Queries the base service on purpose: a subclass sees only its own rows and would miss a rival partner's."""
        if await SubscriptionService.get_active_subscriptions_for_user(user):
            raise AlreadySubscribed()

    @staticmethod
    async def check_subscription_limits(user: User | int) -> None:
        """The Constance read is offloaded because a cold cache resolves it from the database."""
        limit = await sync_to_async(lambda: config.MAX_ACTIVE_SUBSCRIPTIONS_PER_USER)()
        if limit is None:
            return

        active_subscriptions = await SubscriptionService.get_active_subscriptions_for_user(user)

        if len(active_subscriptions) >= limit:
            raise ActiveSubscriptionsLimitReached()

    @classmethod
    async def fetch_subscription_status(cls, user: User) -> SubscriptionStatusResponse | None:
        if active_subscriptions := await cls.get_active_subscriptions_for_user(user):
            subscription = active_subscriptions[0]
            logger.info(
                "Got subscription for status",
                subscription_kind=subscription.kind,
                subscription_id=subscription.id,
                user_id=user.id,
                active_subscriptions_count=len(active_subscriptions),
            )

            return SubscriptionStatusResponse(
                status=subscription.status,
                created_at=subscription.created_at,
                starts_at=await subscription.astarts_at(),
                expires_at=await subscription.aexpires_at(),
                has_access=await subscription.aallows_premium_access(),
                is_trial=subscription.is_trial,
                is_auto_renewing=subscription.is_auto_renewing,
                is_churned=False,
                sku=subscription.sku,
                partner=cls.get_subscription_partner(subscription),
                uuid=subscription.uuid,
            )

        logger.info("No active valid subscriptions found for user", user_id=user.id)

        if paused_subscriptions := await cls.get_paused_subscriptions_for_user(user):
            last_subscription = paused_subscriptions[0]
        else:
            last_subscription = (
                await cls.model.objects.filter(user=user)
                .select_related("partner")
                .prefetch_related("periods")
                .order_by("-periods__ends_at")
                .afirst()
            )

        if not last_subscription:
            return None

        return SubscriptionStatusResponse(
            status=last_subscription.status,
            created_at=last_subscription.created_at,
            starts_at=await last_subscription.astarts_at(),
            expires_at=await last_subscription.aexpires_at(),
            has_access=await last_subscription.aallows_premium_access(),
            is_trial=last_subscription.is_trial,
            is_auto_renewing=last_subscription.is_auto_renewing,
            is_churned=True,
            sku=last_subscription.sku,
            partner=cls.get_subscription_partner(last_subscription),
            uuid=last_subscription.uuid,
        )

    @classmethod
    async def create_subscription(cls, subscription_data: SubscriptionData, period_data: PeriodData) -> SubscriptionType:
        await cls.check_subscription_limits(subscription_data.user)

        subscription = cls.model(**subscription_data.model_dump(exclude_none=True))
        await subscription.asave()

        await subscription.acreate_new_period(
            period_starts_at=period_data.starts_at,
            period_ends_at=period_data.ends_at,
            transaction_id=period_data.transaction_id,
            amount=period_data.amount,
        )

        return subscription

    @staticmethod
    async def update_most_recent_period_ends_at(subscription: SubscriptionType, ends_at: datetime) -> None:
        if await subscription.periods.aexists():
            subscription_most_recent_period = await subscription.periods.afirst()
            subscription_most_recent_period.ends_at = ends_at
            await subscription_most_recent_period.asave()

    @staticmethod
    def get_subscription_partner(subscription: SubscriptionType) -> str:
        return subscription.kind

    @staticmethod
    async def expire_subscription(subscription: SubscriptionType) -> None:
        logger.info("Expiring subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)

        subscription.status = SubscriptionStatus.EXPIRED
        await subscription.asave()

    @staticmethod
    async def revoke_subscription(subscription: SubscriptionType, revoked_at: datetime | None = None) -> None:
        if revoked_at is None:
            revoked_at = timezone.now()

        logger.info("Revoking subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)

        await SubscriptionService.update_most_recent_period_ends_at(subscription, revoked_at)
        await SubscriptionService.expire_subscription(subscription)

    @staticmethod
    async def cancel_subscription_renewal(subscription: SubscriptionType) -> None:
        logger.info(
            "Canceling subscription renewal", subscription_kind=subscription.kind, subscription_id=subscription.id
        )

        subscription.status = SubscriptionStatus.RENEWAL_CANCELED
        await subscription.asave()

    @staticmethod
    async def renew_subscription(
        subscription: SubscriptionType,
        renewal_time: datetime,
        next_period_end: datetime,
        transaction_id: str | None = None,
        amount: Money | None = None,
    ) -> SubscriptionPeriod:
        logger.info(
            "Renewing subscription",
            subscription_kind=subscription.kind,
            subscription_id=subscription.id,
            transaction_id=transaction_id,
            renewal_time=renewal_time,
            next_period_end=next_period_end,
        )

        await SubscriptionService.activate_subscription(subscription)

        return await subscription.acreate_new_period(
            period_starts_at=renewal_time, period_ends_at=next_period_end, transaction_id=transaction_id, amount=amount
        )

    @staticmethod
    async def trial_subscription(subscription: SubscriptionType) -> None:
        logger.info("Setup subscription to trial", subscription_kind=subscription.kind, subscription_id=subscription.id)

        subscription.status = SubscriptionStatus.TRIALING
        await subscription.asave()

    @staticmethod
    async def grace_subscription(subscription: SubscriptionType) -> None:
        logger.info(
            "Moving subscription to grace period", subscription_kind=subscription.kind, subscription_id=subscription.id
        )

        subscription.status = SubscriptionStatus.GRACE_PERIOD
        await subscription.asave()

    @staticmethod
    async def get_existing_subscription_period(
        subscription: SubscriptionType, transaction_id: str
    ) -> SubscriptionPeriod | None:
        try:
            return await SubscriptionPeriod.objects.aget(subscription=subscription, transaction_id=transaction_id)
        except SubscriptionPeriod.DoesNotExist:
            return None

    @staticmethod
    async def billing_retry_subscription(subscription: SubscriptionType) -> None:
        logger.info(
            "Moving subscription to retry_period", subscription_kind=subscription.kind, subscription_id=subscription.id
        )

        subscription.status = SubscriptionStatus.RETRY_PERIOD
        await subscription.asave()

    @staticmethod
    async def hold_subscription(subscription: SubscriptionType, expiry_time: datetime) -> None:
        logger.info(
            "Putting subscription on hold",
            subscription_kind=subscription.kind,
            subscription_id=subscription.id,
            expiry_time=expiry_time,
        )

        await SubscriptionService.update_most_recent_period_ends_at(subscription, expiry_time)
        await SubscriptionService.deactivate_subscription(subscription)

    @staticmethod
    async def pause_subscription(subscription: SubscriptionType) -> None:
        logger.info("Pausing subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)

        subscription.status = SubscriptionStatus.PAUSED
        await subscription.asave()

    @staticmethod
    async def resume_subscription(subscription: SubscriptionType) -> None:
        logger.info("Resuming subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)

        await SubscriptionService.activate_subscription(subscription)

    @staticmethod
    async def activate_subscription(subscription: SubscriptionType) -> None:
        if subscription.status not in SubscriptionStatus.get_active_statuses():
            await SubscriptionService.check_subscription_limits(subscription.user_id)

        logger.info("Activating subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)

        subscription.status = SubscriptionStatus.ACTIVE
        await subscription.asave()

    @staticmethod
    async def deactivate_subscription(subscription: SubscriptionType) -> None:
        logger.info("Deactivating subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)

        subscription.status = SubscriptionStatus.INACTIVE
        await subscription.asave()
