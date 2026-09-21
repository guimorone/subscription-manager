from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from partners.models import PartnerCode, VizioPartner
from partners.webhooks import WebhookAck, WebhookDelivery, parse_json, resolve_partner, verify_hmac

router = Router()

SIGNATURE_HEADER = "X-Vizio-Signature"


@router.post(
    "/vizio",
    auth=None,
    response={200: WebhookAck, **ERROR_RESPONSES},
    summary="Receive a Vizio event",
    description="HMAC-SHA256 of the literal request bytes keyed by the partner's signing key.",
    operation_id="receiveVizioWebhook",
)
async def receive_vizio_webhook(request: HttpRequest) -> WebhookAck:
    async with WebhookDelivery(PartnerCode.VIZIO) as delivery:
        body = request.body
        partner = await resolve_partner(VizioPartner, PartnerCode.VIZIO)
        delivery.bind(partner)

        verify_hmac(body, partner.signing_key, request.headers.get(SIGNATURE_HEADER))
        payload = parse_json(body)
        delivery.describe(event_type=payload.get("event_type"), transaction_id=payload.get("transaction_id"))

    return WebhookAck(received=True)
