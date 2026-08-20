import pytest

from partners.models import (
    AppleAppStorePartner,
    DigiblePartner,
    GooglePlayStorePartner,
    InternalPartner,
    MinuPartner,
    Partner,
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


@pytest.mark.django_db
class TestPartnerModels:
    def test_internal_partner_creation(self, partner_internal):
        assert partner_internal.code == PartnerCode.INTERNAL
        assert isinstance(partner_internal, InternalPartner)
        assert isinstance(partner_internal, Partner)
        assert partner_internal.api_key is not None
        assert partner_internal.kind == partner_internal.code
        assert partner_internal.name == "Internal"
        assert str(partner_internal) == "Internal"

    def test_save_generates_api_key_if_missing(self, db):
        partner = InternalPartner(code=PartnerCode.INTERNAL, description="Test")
        partner.api_key = None
        partner.save()
        assert partner.api_key is not None

    def test_apple_partner_creation(self, partner_apple):
        assert partner_apple.code == PartnerCode.APPLE_APP_STORE
        assert isinstance(partner_apple, AppleAppStorePartner)
        assert partner_apple.api_key is not None

    def test_digible_partner_creation(self, partner_digible):
        assert partner_digible.code == PartnerCode.DIGIBLE
        assert isinstance(partner_digible, DigiblePartner)
        assert partner_digible.api_base_url == "https://digible.com"
        assert partner_digible.api_key is not None

    def test_google_partner_creation(self, partner_google):
        assert partner_google.code == PartnerCode.GOOGLE_PLAY_STORE
        assert isinstance(partner_google, GooglePlayStorePartner)
        assert partner_google.api_key is not None

    def test_minu_partner_creation(self, partner_minu):
        assert partner_minu.code == PartnerCode.MINU
        assert isinstance(partner_minu, MinuPartner)
        assert partner_minu.event_uri == "https://minu.example.com/event"
        assert partner_minu.api_key is not None

    def test_playhub_partner_creation(self, partner_playhub):
        assert partner_playhub.code == PartnerCode.PLAYHUB
        assert isinstance(partner_playhub, PlayhubPartner)
        assert partner_playhub.api_key is not None

    def test_roku_partner_creation(self, partner_roku):
        assert partner_roku.code == PartnerCode.ROKU
        assert isinstance(partner_roku, RokuPartner)
        assert partner_roku.api_key is not None

    def test_samsung_galaxy_partner_creation(self, partner_samsung_galaxy):
        assert partner_samsung_galaxy.code == PartnerCode.SAMSUNG_GALAXY_STORE
        assert isinstance(partner_samsung_galaxy, SamsungGalaxyStorePartner)
        assert partner_samsung_galaxy.api_key is not None

    def test_samsung_tv_partner_creation(self, partner_samsung_tv):
        assert partner_samsung_tv.code == PartnerCode.SAMSUNG_TV
        assert isinstance(partner_samsung_tv, SamsungTvPartner)
        assert partner_samsung_tv.api_key is not None

    def test_stripe_partner_creation(self, partner_stripe):
        assert partner_stripe.code == PartnerCode.STRIPE
        assert isinstance(partner_stripe, StripePartner)
        assert partner_stripe.api_key is not None

    def test_vindi_partner_creation(self, partner_vindi):
        assert partner_vindi.code == PartnerCode.VINDI
        assert isinstance(partner_vindi, VindiPartner)
        assert partner_vindi.api_key is not None

    def test_vizio_partner_creation(self, partner_vizio):
        assert partner_vizio.code == PartnerCode.VIZIO
        assert isinstance(partner_vizio, VizioPartner)
        assert partner_vizio.api_key is not None

    def test_wister_partner_creation(self, partner_wister):
        assert partner_wister.code == PartnerCode.WISTER
        assert isinstance(partner_wister, WisterPartner)
        assert partner_wister.api_key is not None

    def test_regenerate_api_key(self, partner_internal):
        old_key = partner_internal.api_key
        new_key = partner_internal.regenerate_api_key()
        assert old_key != new_key
        assert partner_internal.api_key == new_key

    def test_polymorphic_query(self, partner_internal, partner_stripe):
        partners = list(Partner.objects.all())
        assert len(partners) >= 2

        # Check if they are returned as their specific subclasses
        internal = next(p for p in partners if p.code == PartnerCode.INTERNAL)
        stripe = next(p for p in partners if p.code == PartnerCode.STRIPE)

        assert isinstance(internal, InternalPartner)
        assert isinstance(stripe, StripePartner)
