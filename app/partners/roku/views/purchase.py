from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from partners.models import PartnerCode, RokuPartner, RokuPartnerChannelApiKeys
from partners.roku.clients.roku import RokuClient
from partners.webhooks import resolve_partner
from subscriptions.schemas import CancelRequest, RokuSubscribeRequest, SubscriptionStatusApiResponse
from subscriptions.service import SubscriptionService
from utils.exceptions import HTTPNotFoundException, ProviderNotImplemented

router = Router()


async def _client(channel_id: str) -> RokuClient:
    partner = await resolve_partner(RokuPartner, PartnerCode.ROKU)
    channel = await RokuPartnerChannelApiKeys.objects.filter(channel_id=channel_id, roku_partner_id=partner.pk).afirst()
    if channel is None:
        raise HTTPNotFoundException()

    return RokuClient(partner, channel)


@router.post(
    "/subscribe",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Subscribe from a Roku purchase",
    description="Refused when the account already has an active subscription from any partner.",
    operation_id="subscribeWithRoku",
)
async def subscribe(request: HttpRequest, payload: RokuSubscribeRequest) -> SubscriptionStatusApiResponse:
    await SubscriptionService.assert_not_subscribed(request.auth)
    await SubscriptionService.check_subscription_limits(request.auth)

    client = await _client(payload.channel_id)
    await client.verify_transaction(payload.transaction_id)

    raise ProviderNotImplemented()


@router.post(
    "/{channel_id}/cancel",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Cancel a Roku subscription",
    description="The channel is part of the path because the outbound key is held per channel, not per partner.",
    operation_id="cancelRokuSubscription",
)
async def cancel(request: HttpRequest, channel_id: str, payload: CancelRequest) -> SubscriptionStatusApiResponse:
    client = await _client(channel_id)
    await client.cancel_subscription(str(payload.subscription_uuid))

    raise ProviderNotImplemented()
