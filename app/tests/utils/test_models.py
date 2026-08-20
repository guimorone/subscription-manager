import pytest
from django.core.exceptions import ValidationError

from partners.models import InternalPartner, StripePartner
from subscriptions.models import StripeSubscription, SubscriptionStatus
from users.models import User

pytestmark = pytest.mark.django_db


def test_validate_partner_code_accepts_matching_partner(user: User, partner_stripe: StripePartner) -> None:
    subscription = StripeSubscription(
        user=user,
        partner=partner_stripe,
        status=SubscriptionStatus.ACTIVE,
        subscription_id="sub_1",
        stripe_subscription_status="active",
        price_id="price_1",
    )

    subscription.validate_partner_code()


def test_validate_partner_code_rejects_mismatched_partner(user: User, partner_internal: InternalPartner) -> None:
    subscription = StripeSubscription(
        user=user,
        partner=partner_internal,
        status=SubscriptionStatus.ACTIVE,
        subscription_id="sub_1",
        stripe_subscription_status="active",
        price_id="price_1",
    )

    with pytest.raises(ValidationError) as excinfo:
        subscription.validate_partner_code()

    assert "partner" in excinfo.value.message_dict


def test_save_rejects_mismatched_partner(user: User, partner_internal: InternalPartner) -> None:
    subscription = StripeSubscription(
        user=user,
        partner=partner_internal,
        status=SubscriptionStatus.ACTIVE,
        subscription_id="sub_1",
        stripe_subscription_status="active",
        price_id="price_1",
    )

    with pytest.raises(ValidationError):
        subscription.save()


def test_base_model_sets_timestamps(user: User, partner_stripe: StripePartner) -> None:
    subscription = StripeSubscription.objects.create(
        user=user,
        partner=partner_stripe,
        status=SubscriptionStatus.ACTIVE,
        subscription_id="sub_2",
        stripe_subscription_status="active",
        price_id="price_2",
    )

    assert subscription.created_at is not None
    assert subscription.updated_at is not None
