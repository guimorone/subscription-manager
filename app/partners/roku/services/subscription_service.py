from subscriptions.models import RokuSubscription
from subscriptions.service import SubscriptionService


class RokuSubscriptionService(SubscriptionService[RokuSubscription]):
    model = RokuSubscription
