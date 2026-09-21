from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from partners.models import PartnerCode, SamsungTvPartner
from partners.webhooks import WebhookAck, WebhookDelivery, parse_json, resolve_partner, verify_hmac

router = Router()

SIGNATURE_HEADER = "X-Samsung-Signature"


@router.post(
    "/samsung-tv",
    auth=None,
    response={200: WebhookAck, **ERROR_RESPONSES},
    summary="Receive a Samsung TV event",
    description="HMAC-SHA256 of the literal request bytes keyed by the app security key.",
    operation_id="receiveSamsungTvWebhook",
)
async def receive_samsung_tv_webhook(request: HttpRequest) -> WebhookAck:
    async with WebhookDelivery(PartnerCode.SAMSUNG_TV) as delivery:
        body = request.body
        partner = await resolve_partner(SamsungTvPartner, PartnerCode.SAMSUNG_TV)
        delivery.bind(partner)

        verify_hmac(body, partner.app_security_key, request.headers.get(SIGNATURE_HEADER))
        payload = parse_json(body)
        delivery.describe(event_type=payload.get("event_type"), invoice_id=payload.get("invoice_id"))

    return WebhookAck(received=True)
