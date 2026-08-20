from subscriptions.models import SamsungTvSubscription
from subscriptions.service import SubscriptionService


class SamsungTvSubscriptionService(SubscriptionService[SamsungTvSubscription]):
    model = SamsungTvSubscription
