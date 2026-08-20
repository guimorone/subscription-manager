import pytest

from partners.models import InternalPartner, Partner, PartnerCode


@pytest.mark.django_db
def test_partner_str() -> None:
    partner = InternalPartner.objects.create(code=PartnerCode.INTERNAL, description="Internal")
    assert str(partner) == "Internal"


@pytest.mark.django_db
def test_polymorphic_partner() -> None:
    InternalPartner.objects.create(code=PartnerCode.INTERNAL, description="Internal")
    partner = Partner.objects.get(code=PartnerCode.INTERNAL)
    assert isinstance(partner, InternalPartner)


@pytest.mark.django_db
def test_partner_save_lowercases_code() -> None:
    partner = Partner.objects.create(code="INTERNAL", description="Internal")
    assert partner.code == "internal"


@pytest.mark.django_db
def test_partner_name_property() -> None:
    partner = Partner(code=PartnerCode.APPLE_APP_STORE)
    assert partner.name == "Apple App Store"
