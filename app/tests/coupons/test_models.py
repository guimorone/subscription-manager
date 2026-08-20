from typing import Any

import pytest
from dateutil.relativedelta import relativedelta
from django.core.exceptions import ValidationError
from django.utils import timezone

from coupons.models import CouponCode, InternalCouponCampaing, MinuCouponCampaing
from partners.models import PartnerCode


@pytest.mark.django_db
def test_coupon_campaing_str_with_fixture(coupon_campaign: Any) -> None:
    assert (
        str(coupon_campaign)
        == f"{coupon_campaign.name} Campaing for {coupon_campaign.partner.name} in {coupon_campaign.region}"
    )


@pytest.mark.django_db
def test_coupon_campaing_kind(coupon_campaign: Any) -> None:
    assert coupon_campaign.kind == coupon_campaign.partner.code


@pytest.mark.django_db
def test_get_expected_partner_code() -> None:
    internal = InternalCouponCampaing()
    assert internal.get_expected_partner_code() == PartnerCode.INTERNAL

    minu = MinuCouponCampaing()
    assert minu.get_expected_partner_code() == PartnerCode.MINU


@pytest.mark.django_db
def test_coupon_code_can_redeem_before_start(coupon_campaign: Any) -> None:
    now = timezone.now()
    code = CouponCode.objects.create(
        code="PRE",
        campaing=coupon_campaign,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now + relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    assert code.can_redeem is False


@pytest.mark.django_db
def test_coupon_code_can_redeem_after_end(coupon_campaign: Any) -> None:
    now = timezone.now()
    code = CouponCode.objects.create(
        code="EXP",
        campaing=coupon_campaign,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=30),
        expiration_date=now - relativedelta(days=1),
    )
    assert code.can_redeem is False


@pytest.mark.django_db
def test_coupon_code_can_redeem_at_max(coupon_campaign: Any) -> None:
    now = timezone.now()
    code = CouponCode.objects.create(
        code="MAX",
        campaing=coupon_campaign,
        current_redemptions=10,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    assert code.can_redeem is False


@pytest.mark.django_db
def test_coupon_code_can_redeem_valid(coupon_code: CouponCode) -> None:
    assert coupon_code.can_redeem is True


@pytest.mark.django_db
def test_coupon_code_clean_invalid_dates_raises(coupon_campaign: Any) -> None:
    now = timezone.now()
    code = CouponCode(
        code="INV",
        campaing=coupon_campaign,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now + relativedelta(days=30),
        expiration_date=now,
    )
    with pytest.raises(ValidationError):
        code.clean()
