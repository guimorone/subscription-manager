from typing import Any

import pytest
from django.core.exceptions import ValidationError

from users.models.user_credential import PhoneNumberUserCredential, UserCredentialKind

pytestmark = pytest.mark.django_db


def test_a_credential_saves_with_a_carrier_partner(phone_number_credential: Any) -> None:
    assert phone_number_credential.partner_id is not None
    assert phone_number_credential.kind == UserCredentialKind.PHONE_NUMBER


def test_a_credential_saves_without_a_carrier_partner(phone_number_credential_without_partner: Any) -> None:
    assert phone_number_credential_without_partner.partner_id is None
    assert phone_number_credential_without_partner.kind == UserCredentialKind.PHONE_NUMBER


def test_str_renders_without_a_carrier_partner(phone_number_credential_without_partner: Any) -> None:
    assert str(phone_number_credential_without_partner) == "Phone Number - +5511999999999"


def test_str_names_the_carrier_partner_when_set(phone_number_credential: Any) -> None:
    assert "Digible" in str(phone_number_credential)


def test_value_returns_a_string(phone_number_credential: Any) -> None:
    assert isinstance(phone_number_credential.value, str)


def test_msisdn_is_canonicalised_on_save(user: Any, partner_digible: Any) -> None:
    credential = PhoneNumberUserCredential.objects.create(user=user, partner=partner_digible, msisdn="+541126624882")

    assert str(credential.msisdn) == "+5491126624882"


def test_canonicalisation_is_stable_across_saves(phone_number_credential: Any) -> None:
    before = str(phone_number_credential.msisdn)
    phone_number_credential.save()
    phone_number_credential.refresh_from_db()

    assert str(phone_number_credential.msisdn) == before


def test_the_same_number_cannot_belong_to_two_users(phone_number_credential: Any, user_secondary: Any) -> None:
    with pytest.raises(ValidationError):
        PhoneNumberUserCredential.objects.create(user=user_secondary, msisdn="5401126624882")


def test_find_by_msisdn_resolves_a_legacy_spelling(phone_number_credential: Any) -> None:
    found = PhoneNumberUserCredential.find_by_msisdn("5401126624882")

    assert found is not None
    assert found.pk == phone_number_credential.pk


def test_find_by_msisdn_returns_none_for_an_unknown_number(phone_number_credential: Any) -> None:
    assert PhoneNumberUserCredential.find_by_msisdn("+5511888888888") is None


def test_find_by_msisdn_returns_none_for_a_blank_value(phone_number_credential: Any) -> None:
    assert PhoneNumberUserCredential.find_by_msisdn("") is None


def test_deleting_the_carrier_partner_keeps_the_credential(phone_number_credential: Any, partner_digible: Any) -> None:
    partner_digible.delete()
    phone_number_credential.refresh_from_db()

    assert phone_number_credential.pk is not None
    assert phone_number_credential.partner_id is None


@pytest.mark.django_db(transaction=True)
async def test_afind_by_msisdn_resolves_a_legacy_spelling(phone_number_credential: Any) -> None:
    found = await PhoneNumberUserCredential.afind_by_msisdn("5401126624882")

    assert found is not None
    assert found.pk == phone_number_credential.pk
