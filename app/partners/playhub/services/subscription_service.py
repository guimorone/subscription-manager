from subscriptions.models import PlayhubSubscription
from subscriptions.service import SubscriptionService


class PlayhubSubscriptionService(SubscriptionService[PlayhubSubscription]):
    model = PlayhubSubscription
