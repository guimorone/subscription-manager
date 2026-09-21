from django.http import HttpRequest
from django.utils import timezone
from ninja import Router

from api.headers import ViewerCountry, resolve_viewer_country
from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from coupons.exceptions import CouponNotFoundError
from coupons.models import CouponCode
from coupons.schemas import (
    CouponCheckRequest,
    CouponResponse,
    MinuRedeemRequest,
    RedeemRequest,
    RedemptionResponse,
    StripeRedeemRequest,
)
from coupons.service import CouponService
from subscriptions.models import Subscription

router = Router()


def _coupon_response(coupon: CouponCode) -> CouponResponse:
    return CouponResponse(
        code=coupon.code,
        campaign_name=coupon.campaing.name,
        campaign_partner=str(coupon.campaing.partner.code),
        current_redemptions=coupon.current_redemptions,
        max_redemptions=coupon.max_redemptions,
        start_date=coupon.start_date,
        expiration_date=coupon.expiration_date,
        can_redeem=coupon.can_redeem,
    )


def _redemption_response(coupon_code: str, subscription: Subscription) -> RedemptionResponse:
    return RedemptionResponse(
        code=coupon_code,
        subscription_uuid=subscription.uuid,
        status=str(subscription.status),
        redeemed_at=timezone.now(),
    )


@router.get(
    "/by-code/{code}",
    auth=jwt_bearer,
    response={200: CouponResponse, **ERROR_RESPONSES},
    summary="Look up a coupon by its code",
    description="Reports the code's own usability. The region check is applied by check and redeem.",
    operation_id="getCouponByCode",
)
async def get_coupon_by_code(request: HttpRequest, code: str) -> CouponResponse:
    coupon = await CouponService.get_coupon_by_code(code)
    if coupon is None:
        raise CouponNotFoundError()

    return _coupon_response(coupon)


@router.post(
    "/check",
    auth=jwt_bearer,
    response={200: CouponResponse, **ERROR_RESPONSES},
    summary="Validate a coupon for the caller's region",
    description="Applies every gate redemption applies, so a successful check cannot precede a failed redeem.",
    operation_id="checkCoupon",
)
async def check_coupon(
    request: HttpRequest, payload: CouponCheckRequest, viewer_country: ViewerCountry
) -> CouponResponse:
    country = resolve_viewer_country(request, viewer_country)

    return _coupon_response(await CouponService.get_redeemable_coupon(payload.code, country))


@router.post(
    "/redeem",
    auth=jwt_bearer,
    response={200: RedemptionResponse, **ERROR_RESPONSES},
    summary="Redeem a coupon from an internal campaign",
    operation_id="redeemCoupon",
)
async def redeem_coupon(
    request: HttpRequest, payload: RedeemRequest, viewer_country: ViewerCountry
) -> RedemptionResponse:
    subscription = await CouponService.redeem_internal_coupon(
        request.auth,
        payload.code,
        resolve_viewer_country(request, viewer_country),
        getattr(request, "viewer_postal_code", "") or "",
    )

    return _redemption_response(payload.code, subscription)


@router.post(
    "/redeem/stripe",
    auth=jwt_bearer,
    response={200: RedemptionResponse, **ERROR_RESPONSES},
    summary="Redeem a coupon against an existing Stripe subscription",
    operation_id="redeemStripeCoupon",
)
async def redeem_stripe_coupon(
    request: HttpRequest, payload: StripeRedeemRequest, viewer_country: ViewerCountry
) -> RedemptionResponse:
    subscription = await CouponService.redeem_stripe_coupon(
        request.auth,
        payload.code,
        resolve_viewer_country(request, viewer_country),
        "",
        payload.stripe_subscription_id,
        payload.stripe_subscription_status,
    )

    return _redemption_response(payload.code, subscription)


@router.post(
    "/redeem/minu",
    auth=jwt_bearer,
    response={200: RedemptionResponse, **ERROR_RESPONSES},
    summary="Redeem a coupon from a Minu campaign",
    operation_id="redeemMinuCoupon",
)
async def redeem_minu_coupon(
    request: HttpRequest, payload: MinuRedeemRequest, viewer_country: ViewerCountry
) -> RedemptionResponse:
    subscription = await CouponService.redeem_minu_coupon(
        request.auth,
        payload.code,
        resolve_viewer_country(request, viewer_country),
        "",
        payload.minu_user_identity,
        payload.minu_product_id,
    )

    return _redemption_response(payload.code, subscription)
