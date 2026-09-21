from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from api.security import PartnerAPIKeyAuth
from partners.models import PartnerCode
from partners.webhooks import WebhookAck, WebhookDelivery, parse_json

router = Router()

vindi_api_key = PartnerAPIKeyAuth([PartnerCode.VINDI])


@router.post(
    "/vindi",
    auth=vindi_api_key,
    response={200: WebhookAck, **ERROR_RESPONSES},
    summary="Receive a Vindi event",
    description="The provider does not sign its deliveries, so our inbound api key is the only control here.",
    operation_id="receiveVindiWebhook",
)
async def receive_vindi_webhook(request: HttpRequest) -> WebhookAck:
    async with WebhookDelivery(PartnerCode.VINDI) as delivery:
        delivery.bind(request.auth)

        payload = parse_json(request.body)
        event = payload.get("event") if isinstance(payload.get("event"), dict) else {}
        delivery.describe(event_type=event.get("type"), event_id=event.get("id"))

    return WebhookAck(received=True)
