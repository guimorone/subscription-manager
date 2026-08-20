from subscriptions.models import InternalSubscription
from subscriptions.service import SubscriptionService


class InternalSubscriptionService(SubscriptionService[InternalSubscription]):
    model = InternalSubscription
