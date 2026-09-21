from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import PartnerAPIKeyAuth
from partners.models import PartnerCode
from partners.webhooks import WebhookAck, WebhookDelivery, parse_json

router = Router()

galaxy_store_api_key = PartnerAPIKeyAuth([PartnerCode.SAMSUNG_GALAXY_STORE])


@router.post(
    "/samsung-galaxy-store",
    auth=galaxy_store_api_key,
    response={200: WebhookAck, **ERROR_RESPONSES},
    summary="Receive a Samsung Galaxy Store event",
    description="The provider shares no signing secret, so the delivery is authenticated with our inbound api key.",
    operation_id="receiveSamsungGalaxyStoreWebhook",
)
async def receive_samsung_galaxy_store_webhook(request: HttpRequest) -> WebhookAck:
    async with WebhookDelivery(PartnerCode.SAMSUNG_GALAXY_STORE) as delivery:
        delivery.bind(request.auth)

        payload = parse_json(request.body)
        delivery.describe(event_type=payload.get("event_type"), order_id=payload.get("order_id"))

    return WebhookAck(received=True)
