from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from coupons.exceptions import (
    CouponCannotBeRedeemedError,
    CouponNotFoundError,
    CouponNotInternalCampaignError,
    CouponNotMinuCampaignError,
    CouponNotStripeCampaignError,
    MinuCouponRequiresParamsError,
    StripeCouponCampaignMissingPriceIdError,
    StripeCouponRequiresParamsError,
)
from coupons.models import CouponCode
from coupons.service import CouponService


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_coupon_by_code_found(coupon_code: CouponCode) -> None:
    result = await CouponService.get_coupon_by_code(coupon_code.code)
    assert result is not None
    assert result.code == coupon_code.code


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_coupon_by_code_not_found() -> None:
    result = await CouponService.get_coupon_by_code("NONEXISTENT")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_coupon_campaings_by_name(coupon_campaign: Any) -> None:
    result = await CouponService.get_coupon_campaings_by_name(coupon_campaign.name)
    assert len(result) >= 1
    assert any(c.name == coupon_campaign.name for c in result)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_internal_coupon_not_found(user: Any) -> None:
    with pytest.raises(CouponNotFoundError):
        await CouponService.redeem_internal_coupon(user, "X", "BR")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_internal_coupon_cannot_redeem(user: Any, coupon_code_expired: CouponCode) -> None:
    with pytest.raises(CouponCannotBeRedeemedError):
        await CouponService.redeem_internal_coupon(user, coupon_code_expired.code, "BR")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_internal_coupon_not_internal(user: Any, coupon_campaign_minu: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="MINU-CODE",
        campaing=coupon_campaign_minu,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    with pytest.raises(CouponNotInternalCampaignError):
        await CouponService.redeem_internal_coupon(user, code.code, "BR")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_internal_coupon_success(user: Any, coupon_code: CouponCode) -> None:
    result = await CouponService.redeem_internal_coupon(user, coupon_code.code, "BR", "01310100")
    assert result is not None
    assert result.user_id == user.id
    redemption = await result.coupon_redemptions.afirst()
    assert redemption is not None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_minu_coupon_not_found(user: Any) -> None:
    with pytest.raises(CouponNotFoundError):
        await CouponService.redeem_minu_coupon(user, "X", "BR", "01310100", "minu-id", "product-1")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_minu_coupon_cannot_redeem(user: Any, coupon_campaign_minu: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="MINU-EXPIRED",
        campaing=coupon_campaign_minu,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=30),
        expiration_date=now - relativedelta(days=1),
    )
    with pytest.raises(CouponCannotBeRedeemedError):
        await CouponService.redeem_minu_coupon(user, code.code, "BR", "01310100", "minu-id", "product-1")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_minu_coupon_not_minu(user: Any, coupon_code: CouponCode) -> None:
    with pytest.raises(CouponNotMinuCampaignError):
        await CouponService.redeem_minu_coupon(user, coupon_code.code, "BR", "01310100", "minu-id", "product-1")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_minu_coupon_requires_params(user: Any, coupon_campaign_minu: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="MINU-PARAMS",
        campaing=coupon_campaign_minu,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    with pytest.raises(MinuCouponRequiresParamsError):
        await CouponService.redeem_minu_coupon(user, code.code, "BR", "01310100", "", "product-1")
    with pytest.raises(MinuCouponRequiresParamsError):
        await CouponService.redeem_minu_coupon(user, code.code, "BR", "01310100", "minu-id", "")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_minu_coupon_success(user: Any, coupon_campaign_minu: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="MINU-VALID",
        campaing=coupon_campaign_minu,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    result = await CouponService.redeem_minu_coupon(user, code.code, "BR", "01310100", "minu-identity", "minu-product-id")
    assert result is not None
    assert result.user_id == user.id
    assert result.user_identity == "minu-identity"
    assert result.product_id == "minu-product-id"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_stripe_coupon_not_found(user: Any) -> None:
    with pytest.raises(CouponNotFoundError):
        await CouponService.redeem_stripe_coupon(user, "X", "BR", "01310100", "sub_xxx", "active")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_stripe_coupon_not_stripe(user: Any, coupon_code: CouponCode) -> None:
    with pytest.raises(CouponNotStripeCampaignError):
        await CouponService.redeem_stripe_coupon(user, coupon_code.code, "BR", "01310100", "sub_xxx", "active")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_stripe_coupon_requires_params(user: Any, coupon_campaign_stripe: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="STRIPE-PARAMS",
        campaing=coupon_campaign_stripe,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    with pytest.raises(StripeCouponRequiresParamsError):
        await CouponService.redeem_stripe_coupon(user, code.code, "BR", "01310100", "", "active")
    with pytest.raises(StripeCouponRequiresParamsError):
        await CouponService.redeem_stripe_coupon(user, code.code, "BR", "01310100", "sub_xxx", "")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_stripe_coupon_success(user: Any, coupon_campaign_stripe: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="STRIPE-VALID",
        campaing=coupon_campaign_stripe,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    result = await CouponService.redeem_stripe_coupon(user, code.code, "BR", "01310100", "sub_stripe_123", "active")
    assert result is not None
    assert result.user_id == user.id
    assert result.subscription_id == "sub_stripe_123"
    assert result.stripe_subscription_status == "active"
    assert result.price_id == "price_xxx"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_redeem_stripe_coupon_missing_price_id_raises(user: Any, coupon_campaign_stripe: Any) -> None:
    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="STRIPE-NO-PRICE",
        campaing=coupon_campaign_stripe,
        current_redemptions=0,
        max_redemptions=10,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=30),
    )
    mock_campaing = MagicMock()
    mock_campaing.price_id = ""
    with patch("coupons.service.CouponCampaing") as mock_campaing_cls:
        mock_campaing_cls.objects.aget = AsyncMock(return_value=mock_campaing)
        with pytest.raises(StripeCouponCampaignMissingPriceIdError):
            await CouponService.redeem_stripe_coupon(user, code.code, "BR", "01310100", "sub_xxx", "active")
