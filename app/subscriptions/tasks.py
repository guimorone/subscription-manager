import structlog
from celery import shared_task
from django.db.models import Max
from django.utils import timezone

from subscriptions.models import Subscription, SubscriptionStatus

logger = structlog.get_logger(__name__)


@shared_task(name="subscriptions.expire_ended_subscriptions")
def expire_ended_subscriptions() -> int:
    """
    Expire active subscriptions whose most recent period has already ended.
    """
    now = timezone.now()
    expired = (
        Subscription.objects.filter(status__in=SubscriptionStatus.get_active_statuses())
        .annotate(latest_period_ends_at=Max("periods__ends_at"))
        .filter(latest_period_ends_at__lt=now)
    )

    count = 0
    for subscription in expired.iterator():
        subscription.status = SubscriptionStatus.EXPIRED
        subscription.save(update_fields=["status", "updated_at"])
        logger.info("Expired subscription", subscription_kind=subscription.kind, subscription_id=subscription.id)
        count += 1

    logger.info("Finished expiring ended subscriptions", expired_count=count)

    return count
