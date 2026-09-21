from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from partners.apple_app_store.clients.apple_app_store import AppleAppStoreClient
from partners.models import AppleAppStorePartner, PartnerCode
from partners.webhooks import resolve_partner
from subscriptions.schemas import AppleRestoreRequest, AppleSubscribeRequest, SubscriptionStatusApiResponse
from subscriptions.service import SubscriptionService
from utils.exceptions import ProviderNotImplemented

router = Router()


async def _client() -> AppleAppStoreClient:
    return AppleAppStoreClient(await resolve_partner(AppleAppStorePartner, PartnerCode.APPLE_APP_STORE))


@router.post(
    "/subscribe",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Subscribe from an App Store purchase",
    description="Refused when the account already has an active subscription from any partner.",
    operation_id="subscribeWithAppleAppStore",
)
async def subscribe(request: HttpRequest, payload: AppleSubscribeRequest) -> SubscriptionStatusApiResponse:
    await SubscriptionService.assert_not_subscribed(request.auth)
    await SubscriptionService.check_subscription_limits(request.auth)

    client = await _client()
    await client.verify_transaction(payload.transaction_id)

    raise ProviderNotImplemented()


@router.post(
    "/restore",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse | None, **ERROR_RESPONSES},
    summary="Restore an App Store subscription",
    operation_id="restoreAppleAppStoreSubscription",
)
async def restore(request: HttpRequest, payload: AppleRestoreRequest) -> SubscriptionStatusApiResponse | None:
    client = await _client()
    await client.get_subscription_statuses(payload.original_transaction_id)

    raise ProviderNotImplemented()
