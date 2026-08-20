from subscriptions.models import SamsungGalaxyStoreSubscription
from subscriptions.service import SubscriptionService


class SamsungGalaxyStoreSubscriptionService(SubscriptionService[SamsungGalaxyStoreSubscription]):
    model = SamsungGalaxyStoreSubscription
