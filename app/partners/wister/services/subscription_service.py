from subscriptions.models import WisterSubscription
from subscriptions.service import SubscriptionService


class WisterSubscriptionService(SubscriptionService[WisterSubscription]):
    model = WisterSubscription
