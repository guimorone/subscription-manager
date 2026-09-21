import pytest
from django.contrib import admin

from authentication.models import DeviceCodeSession, JWTSession
from coupons.models import CouponCampaing, CouponCode
from partners.minu.models import MinuTransaction
from partners.models import Partner, StripePartner, WebhookEvent
from profiles.models import Character, Profile
from subscriptions.models import StripeSubscription, Subscription
from territories.models import Region
from users.models import PartnerUserIdCredential, StripeCustomerUserCredential, User, UserCredential


@pytest.mark.parametrize(
    "model",
    [
        Partner,
        StripePartner,
        Subscription,
        StripeSubscription,
        User,
        Profile,
        Character,
        Region,
        CouponCampaing,
        CouponCode,
        JWTSession,
        DeviceCodeSession,
        WebhookEvent,
        MinuTransaction,
        UserCredential,
        StripeCustomerUserCredential,
        PartnerUserIdCredential,
    ],
)
def test_model_is_registered_in_admin(model: type) -> None:
    assert model in admin.site._registry


def test_admin_registry_is_populated() -> None:
    assert len(admin.site._registry) > 30
