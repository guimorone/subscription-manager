from subscriptions.models import AppleAppStoreSubscription
from subscriptions.service import SubscriptionService


class AppleAppStoreSubscriptionService(SubscriptionService[AppleAppStoreSubscription]):
    model = AppleAppStoreSubscription
