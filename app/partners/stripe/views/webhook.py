from django.http import HttpRequest
from ninja import Router

from api.schemas import ERROR_RESPONSES
from partners.models import PartnerCode, StripePartner
from partners.webhooks import (
    STRIPE_SIGNATURE_HEADER,
    WebhookAck,
    WebhookDelivery,
    parse_json,
    resolve_partner,
    verify_stripe_signature,
)

router = Router()


@router.post(
    "/stripe",
    auth=None,
    response={200: WebhookAck, **ERROR_RESPONSES},
    summary="Receive a Stripe event",
    description="Signed over the literal request bytes, so the body is declared untyped and parsed after the check.",
    operation_id="receiveStripeWebhook",
)
async def receive_stripe_webhook(request: HttpRequest) -> WebhookAck:
    async with WebhookDelivery(PartnerCode.STRIPE) as delivery:
        body = request.body
        partner = await resolve_partner(StripePartner, PartnerCode.STRIPE)
        delivery.bind(partner)

        verify_stripe_signature(body, partner.webhook_secret, request.headers.get(STRIPE_SIGNATURE_HEADER))
        payload = parse_json(body)
        delivery.describe(event_id=payload.get("id"), event_type=payload.get("type"))

    return WebhookAck(received=True)
