from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from partners.models import PartnerCode, SamsungGalaxyStorePartner
from partners.samsung_galaxy_store.clients.samsung_galaxy_store import SamsungGalaxyStoreClient
from partners.webhooks import resolve_partner
from subscriptions.schemas import (
    CancelRequest,
    GalaxyStoreRestoreRequest,
    GalaxyStoreSubscribeRequest,
    SubscriptionStatusApiResponse,
)
from subscriptions.service import SubscriptionService
from utils.exceptions import ProviderNotImplemented

router = Router()


async def _client() -> SamsungGalaxyStoreClient:
    return SamsungGalaxyStoreClient(await resolve_partner(SamsungGalaxyStorePartner, PartnerCode.SAMSUNG_GALAXY_STORE))


@router.post(
    "/subscribe",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Subscribe from a Galaxy Store purchase",
    description="Refused when the account already has an active subscription from any partner.",
    operation_id="subscribeWithSamsungGalaxyStore",
)
async def subscribe(request: HttpRequest, payload: GalaxyStoreSubscribeRequest) -> SubscriptionStatusApiResponse:
    await SubscriptionService.assert_not_subscribed(request.auth)
    await SubscriptionService.check_subscription_limits(request.auth)

    client = await _client()
    await client.verify_purchase(payload.purchase_id)

    raise ProviderNotImplemented()


@router.post(
    "/restore",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse | None, **ERROR_RESPONSES},
    summary="Restore a Galaxy Store subscription",
    operation_id="restoreSamsungGalaxyStoreSubscription",
)
async def restore(request: HttpRequest, payload: GalaxyStoreRestoreRequest) -> SubscriptionStatusApiResponse | None:
    client = await _client()
    await client.get_subscription(payload.subscription_id)

    raise ProviderNotImplemented()


@router.post(
    "/cancel",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Cancel a Galaxy Store subscription",
    operation_id="cancelSamsungGalaxyStoreSubscription",
)
async def cancel(request: HttpRequest, payload: CancelRequest) -> SubscriptionStatusApiResponse:
    client = await _client()
    await client.cancel_subscription(str(payload.subscription_uuid))

    raise ProviderNotImplemented()
