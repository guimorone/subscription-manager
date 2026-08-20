from subscriptions.models import StripeSubscription
from subscriptions.service import SubscriptionService


class StripeSubscriptionService(SubscriptionService[StripeSubscription]):
    model = StripeSubscription
