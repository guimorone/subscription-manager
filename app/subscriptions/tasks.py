from datetime import timedelta
from typing import Final

import structlog
from celery import shared_task
from django.db.models import Max
from django.utils import timezone

from subscriptions.models import Subscription, SubscriptionStatus

logger = structlog.get_logger(__name__)

EXPIRY_LAG: Final[timedelta] = timedelta(hours=24)
DUNNING_STATUSES: Final[tuple[str, ...]] = (SubscriptionStatus.GRACE_PERIOD, SubscriptionStatus.RETRY_PERIOD)


@shared_task(name="subscriptions.expire_ended_subscriptions")
def expire_ended_subscriptions() -> int:
    """
    Expire active subscriptions whose most recent period ended more than the lag ago.

    Subscriptions in a dunning status are left alone: the partner is still retrying the charge and
    owns the outcome. The lag absorbs a partner renewal that lands slightly after the period ends.
    """
    cutoff = timezone.now() - EXPIRY_LAG
    expired = (
        Subscription.objects.filter(status__in=SubscriptionStatus.get_active_statuses())
        .exclude(status__in=DUNNING_STATUSES)
        .annotate(latest_period_ends_at=Max("periods__ends_at"))
        .filter(latest_period_ends_at__lt=cutoff)
    )

    count = 0
    for subscription in expired.iterator():
        subscription.status = SubscriptionStatus.EXPIRED
        subscription.save(update_fields=["status", "updated_at"])
        logger.info("Expired subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)
        count += 1

    logger.info("Finished expiring ended subscriptions", expired_count=count)

    return count
