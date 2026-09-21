from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from partners.google_play_store.clients.google_play_store import GooglePlayStoreClient
from partners.models import GooglePlayStorePartner, PartnerCode
from partners.webhooks import resolve_partner
from subscriptions.schemas import GoogleRestoreRequest, GoogleSubscribeRequest, SubscriptionStatusApiResponse
from subscriptions.service import SubscriptionService
from utils.exceptions import ProviderNotImplemented

router = Router()


async def _client() -> GooglePlayStoreClient:
    return GooglePlayStoreClient(await resolve_partner(GooglePlayStorePartner, PartnerCode.GOOGLE_PLAY_STORE))


@router.post(
    "/subscribe",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Subscribe from a Play Store purchase",
    description="Refused when the account already has an active subscription from any partner.",
    operation_id="subscribeWithGooglePlayStore",
)
async def subscribe(request: HttpRequest, payload: GoogleSubscribeRequest) -> SubscriptionStatusApiResponse:
    await SubscriptionService.assert_not_subscribed(request.auth)
    await SubscriptionService.check_subscription_limits(request.auth)

    client = await _client()
    await client.get_subscription_purchase(payload.purchase_token)

    raise ProviderNotImplemented()


@router.post(
    "/restore",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse | None, **ERROR_RESPONSES},
    summary="Restore a Play Store subscription",
    operation_id="restoreGooglePlayStoreSubscription",
)
async def restore(request: HttpRequest, payload: GoogleRestoreRequest) -> SubscriptionStatusApiResponse | None:
    client = await _client()
    await client.get_subscription_purchase(payload.purchase_token)

    raise ProviderNotImplemented()
