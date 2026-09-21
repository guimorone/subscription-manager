from django.http import HttpRequest
from ninja import Query, Router

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from partners.models import PartnerCode, StripePartner
from partners.stripe.clients.stripe import StripeClient
from partners.webhooks import resolve_partner
from subscriptions.schemas import (
    CancelRequest,
    CouponValidationResponse,
    PriceResponse,
    SetupIntentResponse,
    StripeCouponQuery,
    StripePriceQuery,
    StripeSetupConfirmRequest,
    StripeSubscribeRequest,
    SubscriptionStatusApiResponse,
)
from subscriptions.service import SubscriptionService
from utils.exceptions import ProviderNotImplemented

router = Router()


async def _client() -> StripeClient:
    return StripeClient(await resolve_partner(StripePartner, PartnerCode.STRIPE))


@router.post(
    "/setup",
    auth=jwt_bearer,
    response={200: SetupIntentResponse, **ERROR_RESPONSES},
    summary="Start card collection",
    operation_id="createStripeSetupIntent",
)
async def create_setup_intent(request: HttpRequest) -> SetupIntentResponse:
    client = await _client()
    intent = await client.create_setup_intent(None)

    return SetupIntentResponse(**intent)


@router.post(
    "/setup/confirm",
    auth=jwt_bearer,
    response={200: SetupIntentResponse, **ERROR_RESPONSES},
    summary="Confirm card collection",
    operation_id="confirmStripeSetupIntent",
)
async def confirm_setup_intent(request: HttpRequest, payload: StripeSetupConfirmRequest) -> SetupIntentResponse:
    client = await _client()
    intent = await client.confirm_setup_intent(payload.setup_intent_id)

    return SetupIntentResponse(**intent)


@router.post(
    "/subscribe",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Subscribe through Stripe",
    description="Refused when the account already has an active subscription from any partner.",
    operation_id="subscribeWithStripe",
)
async def subscribe(request: HttpRequest, payload: StripeSubscribeRequest) -> SubscriptionStatusApiResponse:
    await SubscriptionService.assert_not_subscribed(request.auth)
    await SubscriptionService.check_subscription_limits(request.auth)

    client = await _client()
    await client.create_subscription("", payload.price_id, payload.coupon_code)

    raise ProviderNotImplemented()


@router.post(
    "/cancel",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Cancel a Stripe subscription",
    operation_id="cancelStripeSubscription",
)
async def cancel(request: HttpRequest, payload: CancelRequest) -> SubscriptionStatusApiResponse:
    client = await _client()
    await client.cancel_subscription(str(payload.subscription_uuid))

    raise ProviderNotImplemented()


@router.get(
    "/price",
    auth=jwt_bearer,
    response={200: PriceResponse, **ERROR_RESPONSES},
    summary="Read a Stripe price",
    operation_id="getStripePrice",
)
async def get_price(request: HttpRequest, filters: Query[StripePriceQuery]) -> PriceResponse:
    client = await _client()
    price = await client.get_price(filters.price_id)

    return PriceResponse(**price)


@router.get(
    "/coupon",
    auth=jwt_bearer,
    response={200: CouponValidationResponse, **ERROR_RESPONSES},
    summary="Validate a Stripe coupon",
    description="Provider-side coupons only. Our own campaigns are served by the coupons router.",
    operation_id="getStripeCoupon",
)
async def get_coupon(request: HttpRequest, filters: Query[StripeCouponQuery]) -> CouponValidationResponse:
    client = await _client()
    coupon = await client.get_coupon(filters.code)

    return CouponValidationResponse(**coupon)
