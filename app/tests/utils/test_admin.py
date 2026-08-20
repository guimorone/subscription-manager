from typing import Any, cast

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.backends.db import SessionStore
from django.db import models
from django.http import HttpRequest

from partners.admin.partner import PartnerAdmin
from partners.models import InternalPartner, Partner, PartnerCode, StripePartner
from subscriptions.admin.subscription import StripeSubscriptionAdmin
from subscriptions.models import StripeSubscription

pytestmark = pytest.mark.django_db


def _request() -> HttpRequest:
    request = HttpRequest()
    request.method = "GET"
    request.session = SessionStore()
    request._messages = FallbackStorage(request)

    return request


@pytest.fixture
def partner_admin() -> PartnerAdmin:
    return PartnerAdmin(Partner, AdminSite())


def test_regenerate_api_key_changes_and_persists(partner_admin: PartnerAdmin, partner_internal: InternalPartner) -> None:
    original = partner_internal.api_key

    response = partner_admin.regenerate_api_key(_request(), partner_internal.pk)

    partner_internal.refresh_from_db()
    assert partner_internal.api_key != original
    assert response.status_code == 302
    assert str(partner_internal.pk) in response.url


def test_regenerate_all_api_keys_rotates_every_partner(
    partner_admin: PartnerAdmin, partner_internal: InternalPartner, partner_stripe: StripePartner
) -> None:
    originals = {partner_internal.pk: partner_internal.api_key, partner_stripe.pk: partner_stripe.api_key}

    response = partner_admin.regenerate_all_api_keys(_request())

    for partner in (partner_internal, partner_stripe):
        partner.refresh_from_db()
        assert partner.api_key != originals[partner.pk]

    assert response.status_code == 302


def test_partner_code_filter_scopes_queryset_to_expected_code(partner_internal: Any, partner_stripe: Any) -> None:
    admin = StripeSubscriptionAdmin(StripeSubscription, AdminSite())
    db_field = cast(models.ForeignKey, StripeSubscription._meta.get_field("partner"))

    formfield = admin.formfield_for_foreignkey(db_field, _request())

    codes = set(formfield.queryset.values_list("code", flat=True))
    assert codes == {PartnerCode.STRIPE}


def test_base_admin_appends_timestamp_columns(partner_admin: PartnerAdmin) -> None:
    request = _request()

    assert "created_at" in partner_admin.get_list_display(request)
    assert "updated_at" in partner_admin.get_list_display(request)
    assert "created_at" in partner_admin.get_list_filter(request)


def test_readonly_fields_only_gain_timestamps_on_change(
    partner_admin: PartnerAdmin, partner_internal: InternalPartner
) -> None:
    request = _request()

    assert "created_at" not in partner_admin.get_readonly_fields(request)
    assert "created_at" in partner_admin.get_readonly_fields(request, partner_internal)
