from subscriptions.models import VizioSubscription
from subscriptions.service import SubscriptionService


class VizioSubscriptionService(SubscriptionService[VizioSubscription]):
    model = VizioSubscription
