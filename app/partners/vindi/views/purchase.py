from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from partners.models import PartnerCode, VindiPartner
from partners.vindi.clients.vindi import VindiClient
from partners.webhooks import resolve_partner
from subscriptions.schemas import (
    CustomerResponse,
    SubscriptionStatusApiResponse,
    VindiCreateUserRequest,
    VindiSubscribeRequest,
)
from subscriptions.service import SubscriptionService
from utils.exceptions import ProviderNotImplemented

router = Router()


async def _client() -> VindiClient:
    return VindiClient(await resolve_partner(VindiPartner, PartnerCode.VINDI))


@router.post(
    "/create-user",
    auth=jwt_bearer,
    response={200: CustomerResponse, **ERROR_RESPONSES},
    summary="Create the provider-side customer",
    description="Separate from subscribing because the customer id is stored as a user credential first.",
    operation_id="createVindiUser",
)
async def create_user(request: HttpRequest, payload: VindiCreateUserRequest) -> CustomerResponse:
    client = await _client()
    await client.create_customer(payload.email, payload.name)

    raise ProviderNotImplemented()


@router.post(
    "/subscribe",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Subscribe through Vindi",
    description="Refused when the account already has an active subscription from any partner.",
    operation_id="subscribeWithVindi",
)
async def subscribe(request: HttpRequest, payload: VindiSubscribeRequest) -> SubscriptionStatusApiResponse:
    await SubscriptionService.assert_not_subscribed(request.auth)
    await SubscriptionService.check_subscription_limits(request.auth)

    client = await _client()
    await client.create_subscription(payload.customer_id or "", payload.plan_code)

    raise ProviderNotImplemented()
