from subscriptions.models import VindiSubscription
from subscriptions.service import SubscriptionService


class VindiSubscriptionService(SubscriptionService[VindiSubscription]):
    model = VindiSubscription
