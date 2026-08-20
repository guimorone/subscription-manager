from subscriptions.models import DigibleSubscription
from subscriptions.service import SubscriptionService


class DigibleSubscriptionService(SubscriptionService[DigibleSubscription]):
    model = DigibleSubscription
