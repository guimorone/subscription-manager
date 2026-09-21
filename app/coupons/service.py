from datetime import datetime, timedelta

from django.utils import timezone

from coupons.exceptions import (
    CouponCannotBeRedeemedError,
    CouponNotFoundError,
    CouponNotInternalCampaignError,
    CouponNotMinuCampaignError,
    CouponNotStripeCampaignError,
    CouponRegionMismatchError,
    MinuCouponRequiresParamsError,
    StripeCouponCampaignMissingPriceIdError,
    StripeCouponRequiresParamsError,
)
from coupons.models import CouponCode, CouponRedemption
from coupons.models.coupon_campaing import CouponCampaing
from partners.models import PartnerCode
from subscriptions.models import (
    InternalSubscription,
    MinuSubscription,
    StripeSubscription,
    Subscription,
    SubscriptionStatus,
)
from territories.models import Region
from territories.service import TerritoryService
from users.models import User
from utils.exceptions import MissingViewerCountry


class CouponService:
    @staticmethod
    async def get_coupon_by_code(code: str) -> CouponCode | None:
        try:
            return await CouponCode.objects.select_related("campaing__partner").aget(code=code)
        except CouponCode.DoesNotExist:
            return None

    @staticmethod
    async def get_coupon_campaings_by_name(name: str) -> list[CouponCampaing]:
        return [c async for c in CouponCampaing.objects.filter(name=name).select_related("region", "partner")]

    @staticmethod
    async def redeem_internal_coupon(user: User, code: str, country: str, zip_code: str = "") -> InternalSubscription:
        coupon = await CouponService.get_redeemable_coupon(code, country)
        if coupon.campaing.partner.code != PartnerCode.INTERNAL:
            raise CouponNotInternalCampaignError()

        start = timezone.now()
        subscription = InternalSubscription(user=user, partner=coupon.campaing.partner, status=SubscriptionStatus.ACTIVE)
        await CouponService.save_redemption(user, coupon, subscription, start, country, zip_code)

        return subscription

    @staticmethod
    async def redeem_minu_coupon(
        user: User, code: str, country: str, zip_code: str, minu_user_identity: str, minu_product_id: str
    ) -> MinuSubscription:
        coupon = await CouponService.get_redeemable_coupon(code, country)
        if coupon.campaing.partner.code != PartnerCode.MINU:
            raise CouponNotMinuCampaignError()
        if not minu_user_identity or not minu_product_id:
            raise MinuCouponRequiresParamsError()

        start = timezone.now()
        subscription = MinuSubscription(
            user=user,
            partner=coupon.campaing.partner,
            status=SubscriptionStatus.ACTIVE,
            user_identity=minu_user_identity,
            product_id=minu_product_id,
        )
        await CouponService.save_redemption(user, coupon, subscription, start, country, zip_code)

        return subscription

    @staticmethod
    async def redeem_stripe_coupon(
        user: User, code: str, country: str, zip_code: str, stripe_subscription_id: str, stripe_subscription_status: str
    ) -> StripeSubscription:
        coupon = await CouponService.get_redeemable_coupon(code, country)
        if coupon.campaing.partner.code != PartnerCode.STRIPE:
            raise CouponNotStripeCampaignError()
        if not stripe_subscription_id or not stripe_subscription_status:
            raise StripeCouponRequiresParamsError()

        stripe_campaing = await CouponCampaing.objects.aget(pk=coupon.campaing_id)
        price_id = getattr(stripe_campaing, "price_id", None)
        if not price_id:
            raise StripeCouponCampaignMissingPriceIdError()

        start = timezone.now()
        subscription = StripeSubscription(
            user=user,
            partner=coupon.campaing.partner,
            status=SubscriptionStatus.ACTIVE,
            subscription_id=stripe_subscription_id,
            stripe_subscription_status=stripe_subscription_status,
            price_id=price_id,
        )
        await CouponService.save_redemption(user, coupon, subscription, start, country, zip_code)

        return subscription

    @staticmethod
    async def save_redemption(
        user: User, coupon: CouponCode, subscription: Subscription, start: datetime, country: str, zip_code: str
    ) -> CouponRedemption:
        end = start + timedelta(days=coupon.campaing.duration_in_days)
        await subscription.asave()
        await subscription.acreate_new_period(period_starts_at=start, period_ends_at=end)

        redemption = CouponRedemption(
            user=user,
            subscription=subscription,
            coupon_code=coupon,
            redeemed_at=start,
            country=country,
            zip_code=zip_code,
        )
        await redemption.asave()

        coupon.current_redemptions += 1
        await coupon.asave()

        return redemption

    @staticmethod
    async def assert_country_allowed(campaing: CouponCampaing, country: str) -> None:
        """Region membership is include-only, and a campaign with no region is open to every country."""
        if not country:
            raise MissingViewerCountry()

        region_id = campaing.region_id
        if region_id is None:
            return

        region = await Region.objects.aget(pk=region_id)
        if country.upper() not in await TerritoryService.get_countries_in_region(region.code):
            raise CouponRegionMismatchError()

    @staticmethod
    async def get_redeemable_coupon(code: str, country: str) -> CouponCode:
        """Resolve a coupon and apply every gate redemption applies, so a check cannot disagree with a redeem."""
        coupon = await CouponService.get_coupon_by_code(code)
        if coupon is None:
            raise CouponNotFoundError()

        await CouponService.assert_country_allowed(coupon.campaing, country)
        if not coupon.can_redeem:
            raise CouponCannotBeRedeemedError()

        return coupon
