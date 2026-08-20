from subscriptions.models import MinuSubscription
from subscriptions.service import SubscriptionService


class MinuSubscriptionService(SubscriptionService[MinuSubscription]):
    model = MinuSubscription
