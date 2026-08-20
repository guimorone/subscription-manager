from subscriptions.models import GooglePlayStoreSubscription
from subscriptions.service import SubscriptionService


class GooglePlayStoreSubscriptionService(SubscriptionService[GooglePlayStoreSubscription]):
    model = GooglePlayStoreSubscription
