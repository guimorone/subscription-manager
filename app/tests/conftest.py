import uuid
from base64 import b64encode
from collections.abc import Iterator
from datetime import date

import pytest
from constance import config as constance_config
from dateutil.relativedelta import relativedelta
from django.core.cache import cache
from django.test import AsyncClient
from django.utils import timezone

from authentication.models import DeviceCodeSession, JWTSession
from coupons.models import CouponCode
from coupons.models.coupon_campaing import InternalCouponCampaing, MinuCouponCampaing, StripeCouponCampaing
from partners.models import (
    AppleAppStorePartner,
    DigiblePartner,
    GooglePlayStorePartner,
    InternalPartner,
    MinuPartner,
    PartnerCode,
    PlayhubPartner,
    RokuPartner,
    SamsungGalaxyStorePartner,
    SamsungTvPartner,
    StripePartner,
    VindiPartner,
    VizioPartner,
    WisterPartner,
)
from profiles.models import Character, Profile, ProfileLimit
from subscriptions.models import InternalSubscription, SubscriptionPeriod, SubscriptionStatus
from territories.models import Region
from users.models import User
from users.models.user_address import UserAddress
from users.models.user_agreement import UserAgreement
from users.models.user_credential import PhoneNumberUserCredential
from users.models.user_identity_document import UserIdentityDocument, UserIdentityDocumentType
from utils.auth import generate_access_token


@pytest.fixture(autouse=True)
def reset_throttles() -> Iterator[None]:
    """Fixed-window counters live in Valkey, so one test's requests would otherwise throttle the next test's."""
    client = cache._cache.get_client()
    pattern = cache.make_key("throttle:*")

    keys = list(client.scan_iter(match=pattern))
    if keys:
        client.delete(*keys)

    yield


@pytest.fixture
def user(db):
    return User.objects.create_user(
        email=f"test-{uuid.uuid4().hex}@example.com",
        password="testpass123",
        is_active=True,
    )


@pytest.fixture
def user_secondary(db):
    return User.objects.create_user(
        email=f"test-{uuid.uuid4().hex}@example.com",
        password="testpass123",
        is_active=True,
    )


@pytest.fixture
def partner_internal(db):
    return InternalPartner.objects.create(
        code=PartnerCode.INTERNAL, description="Internal", application_package_name="com.test.app"
    )


@pytest.fixture
def partner_apple(db):
    return AppleAppStorePartner.objects.create(
        code=PartnerCode.APPLE_APP_STORE,
        description="Apple",
        bundle_id="b1",
        web_bundle_id="wb1",
        private_key="pk1",
        issuer_id=uuid.uuid4(),
        key_id="k1",
    )


@pytest.fixture
def partner_digible(db):
    return DigiblePartner.objects.create(
        code=PartnerCode.DIGIBLE,
        description="Digible",
        api_base_url="https://digible.com",
        endpoint="e1",
        endpoint_claro_co="e2",
        endpoint_cancellation="e3",
        username="u1",
        password="p1",
        digible_partner_id=1,
        partner_password="pp1",
    )


@pytest.fixture
def partner_google(db):
    return GooglePlayStorePartner.objects.create(
        code=PartnerCode.GOOGLE_PLAY_STORE, description="Google", credentials={"type": "service_account"}
    )


@pytest.fixture
def partner_minu(db):
    return MinuPartner.objects.create(
        code=PartnerCode.MINU,
        description="Minu",
        event_uri="https://minu.example.com/event",
        username="u1",
        password="p1",
        authorization_token="at1",
    )


@pytest.fixture
def partner_playhub(db):
    return PlayhubPartner.objects.create(code=PartnerCode.PLAYHUB, description="Playhub", username="u1", password="p1")


@pytest.fixture
def partner_roku(db):
    return RokuPartner.objects.create(code=PartnerCode.ROKU, description="Roku")


@pytest.fixture
def partner_samsung_galaxy(db):
    return SamsungGalaxyStorePartner.objects.create(
        code=PartnerCode.SAMSUNG_GALAXY_STORE,
        description="Samsung Galaxy",
        api_base_url="https://samsung.com",
        service_account_id=uuid.uuid4(),
        public_key="pub1",
        private_key="priv1",
        package_name="pkg1",
    )


@pytest.fixture
def partner_samsung_tv(db):
    return SamsungTvPartner.objects.create(code=PartnerCode.SAMSUNG_TV, description="Samsung TV", app_security_key="sk1")


@pytest.fixture
def partner_stripe(db):
    return StripePartner.objects.create(
        code=PartnerCode.STRIPE,
        description="Stripe",
        secret_key="sk_test_xxx",
        webhook_secret="whsec_xxx",
    )


@pytest.fixture
def partner_vindi(db):
    return VindiPartner.objects.create(code=PartnerCode.VINDI, description="Vindi", api_base_url="https://vindi.com")


@pytest.fixture
def partner_vizio(db):
    return VizioPartner.objects.create(
        code=PartnerCode.VIZIO, description="Vizio", app_key_id="akid1", app_key_secret="aks1", signing_key="sk1"
    )


@pytest.fixture
def partner_wister(db):
    return WisterPartner.objects.create(code=PartnerCode.WISTER, description="Wister", username="u1", password="p1")


@pytest.fixture
def partner(db, partner_internal):
    return partner_internal


@pytest.fixture
def region(db):
    return Region.objects.create(code="BR", countries=["BR"])


@pytest.fixture
def jwt_session(db, user):
    return JWTSession.objects.create(user=user)


@pytest.fixture
def device_code_session(db, partner):
    return DeviceCodeSession.objects.create(partner=partner)


@pytest.fixture
def device_code_session_with_jwt(db, partner, jwt_session):
    return DeviceCodeSession.objects.create(partner=partner, jwt_session=jwt_session)


@pytest.fixture
def coupon_campaign_internal(db, partner_internal, region):
    return InternalCouponCampaing.objects.create(
        name="Test Internal",
        region=region,
        partner=partner_internal,
        duration_in_days=30,
    )


@pytest.fixture
def coupon_campaign_minu(db, partner_minu, region):
    return MinuCouponCampaing.objects.create(
        name="Test Minu",
        region=region,
        partner=partner_minu,
        duration_in_days=30,
    )


@pytest.fixture
def coupon_campaign_stripe(db, partner_stripe, region):
    return StripeCouponCampaing.objects.create(
        name="Test Stripe",
        region=region,
        partner=partner_stripe,
        duration_in_days=30,
        price_id="price_xxx",
    )


@pytest.fixture
def coupon_campaign(db, coupon_campaign_internal):
    return coupon_campaign_internal


@pytest.fixture
def coupon_code(db, coupon_campaign):
    now = timezone.now()
    return CouponCode.objects.create(
        code="ABC-123-XYZ",
        campaing=coupon_campaign,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )


@pytest.fixture
def coupon_code_expired(db, coupon_campaign):
    now = timezone.now()
    return CouponCode.objects.create(
        code="EXPIRED-CODE",
        campaing=coupon_campaign,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=30),
        expiration_date=now - relativedelta(days=1),
    )


@pytest.fixture
def subscription(db, user, partner_internal):
    return InternalSubscription.objects.create(
        user=user,
        partner=partner_internal,
        status=SubscriptionStatus.ACTIVE,
    )


@pytest.fixture
def subscription_period(db, subscription):
    now = timezone.now()
    return SubscriptionPeriod.objects.create(
        subscription=subscription,
        starts_at=now,
        ends_at=now + relativedelta(days=30),
    )


@pytest.fixture
def character(db):
    return Character.objects.create(
        name="TestChar",
        age_from=0,
        age_to=12,
        image_url="https://example.com/img.png",
    )


@pytest.fixture
def profile(db, user, character):
    return Profile.objects.create(
        user=user,
        name="TestProfile",
        birthday=date(2020, 1, 1),
        character=character,
    )


@pytest.fixture
def user_address(db, user):
    return UserAddress.objects.create(
        user=user,
        country="BR",
        city="São Paulo",
        street="Rua Test",
        zip_code="01310100",
    )


@pytest.fixture
def user_agreement(db, user):
    return UserAgreement.objects.create(
        user=user,
        kind="terms_of_use",
        version="1.0",
    )


@pytest.fixture
def user_identity_document(db, user):
    return UserIdentityDocument.objects.create(
        user=user,
        kind=UserIdentityDocumentType.BR_CPF,
        identity_code="11144477735",
    )


@pytest.fixture
def profile_limit(db, profile):
    return ProfileLimit.objects.create(
        profile=profile,
        all_activities=120,
        games=30,
        books=30,
        videos=60,
    )


@pytest.fixture
def phone_number_credential(db, user, partner_digible):
    return PhoneNumberUserCredential.objects.create(user=user, partner=partner_digible, msisdn="+5491126624882")


@pytest.fixture
def phone_number_credential_without_partner(db, user_secondary):
    return PhoneNumberUserCredential.objects.create(user=user_secondary, msisdn="+5511999999999")


@pytest.fixture
def api_client():
    return AsyncClient()


@pytest.fixture
def access_token(db, jwt_session):
    return generate_access_token(jwt_session.uuid, None)


@pytest.fixture
def bearer_headers(access_token):
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
def api_key_headers(db, partner_internal):
    return {"x-api-key": partner_internal.api_key}


@pytest.fixture
def basic_auth_headers(db, partner_digible):
    raw = f"{partner_digible.username}:{partner_digible.password}".encode()

    return {"Authorization": f"Basic {b64encode(raw).decode()}"}


@pytest.fixture
def patch_constance_limits(db, monkeypatch):
    monkeypatch.setattr(constance_config, "MAX_ACTIVE_SESSIONS_PER_USER", None)
    monkeypatch.setattr(constance_config, "MAX_ACTIVE_SUBSCRIPTIONS_PER_USER", None)
