import hashlib
import hmac
import json
from http import HTTPStatus
from typing import Any

import pytest

from partners.models import WebhookEvent, WebhookEventStatus

pytestmark = pytest.mark.django_db(transaction=True)

BASE_URL = "/api/v1/webhooks"


def _stripe_header(body: bytes, secret: str, timestamp: str = "1700000000") -> str:
    signature = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()

    return f"t={timestamp},v1={signature}"


def _hex_signature(body: bytes, secret: str, algorithm: str = "sha256") -> str:
    return hmac.new(secret.encode(), body, algorithm).hexdigest()


async def _events(status: WebhookEventStatus) -> list[WebhookEvent]:
    return [event async for event in WebhookEvent.objects.filter(status=status)]


async def test_a_valid_stripe_delivery_is_accepted_and_recorded(api_client: Any, partner_stripe: Any) -> None:
    body = json.dumps({"id": "evt_1", "type": "invoice.paid"}).encode()

    response = await api_client.post(
        f"{BASE_URL}/stripe",
        body,
        content_type="application/json",
        headers={"Stripe-Signature": _stripe_header(body, partner_stripe.webhook_secret)},
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"received": True}

    succeeded = await _events(WebhookEventStatus.SUCCEEDED)
    assert len(succeeded) == 1
    assert succeeded[0].details == {"event_id": "evt_1", "event_type": "invoice.paid"}


async def test_a_bad_stripe_signature_is_rejected_and_still_recorded(api_client: Any, partner_stripe: Any) -> None:
    body = json.dumps({"id": "evt_2", "type": "invoice.paid"}).encode()

    response = await api_client.post(
        f"{BASE_URL}/stripe",
        body,
        content_type="application/json",
        headers={"Stripe-Signature": _stripe_header(body, "wrong-secret")},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED

    failed = await _events(WebhookEventStatus.FAILED)
    assert len(failed) == 1
    assert failed[0].partner_code == "stripe"


async def test_a_missing_stripe_signature_is_rejected(api_client: Any, partner_stripe: Any) -> None:
    response = await api_client.post(f"{BASE_URL}/stripe", b"{}", content_type="application/json")

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert len(await _events(WebhookEventStatus.FAILED)) == 1


async def test_a_stripe_delivery_without_a_configured_partner_is_rejected(api_client: Any) -> None:
    response = await api_client.post(
        f"{BASE_URL}/stripe", b"{}", content_type="application/json", headers={"Stripe-Signature": "t=1,v1=abc"}
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED

    failed = await _events(WebhookEventStatus.FAILED)
    assert len(failed) == 1
    assert failed[0].partner is None
    assert failed[0].partner_code == "stripe"


async def test_a_signature_over_different_bytes_is_rejected(api_client: Any, partner_stripe: Any) -> None:
    signed = json.dumps({"id": "evt_3"}).encode()
    header = _stripe_header(signed, partner_stripe.webhook_secret)

    response = await api_client.post(
        f"{BASE_URL}/stripe", signed + b" ", content_type="application/json", headers={"Stripe-Signature": header}
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_a_valid_vizio_delivery_is_accepted(api_client: Any, partner_vizio: Any) -> None:
    body = json.dumps({"event_type": "purchase", "transaction_id": "tx-1"}).encode()

    response = await api_client.post(
        f"{BASE_URL}/vizio",
        body,
        content_type="application/json",
        headers={"X-Vizio-Signature": _hex_signature(body, partner_vizio.signing_key)},
    )

    assert response.status_code == HTTPStatus.OK
    assert len(await _events(WebhookEventStatus.SUCCEEDED)) == 1


async def test_a_vizio_delivery_signed_with_the_wrong_key_is_rejected(api_client: Any, partner_vizio: Any) -> None:
    body = b"{}"

    response = await api_client.post(
        f"{BASE_URL}/vizio",
        body,
        content_type="application/json",
        headers={"X-Vizio-Signature": _hex_signature(body, partner_vizio.app_key_secret)},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_a_valid_samsung_tv_delivery_is_accepted(api_client: Any, partner_samsung_tv: Any) -> None:
    body = json.dumps({"event_type": "renewal", "invoice_id": "inv-1"}).encode()

    response = await api_client.post(
        f"{BASE_URL}/samsung-tv",
        body,
        content_type="application/json",
        headers={"X-Samsung-Signature": _hex_signature(body, partner_samsung_tv.app_security_key)},
    )

    assert response.status_code == HTTPStatus.OK


async def test_the_galaxy_store_delivery_needs_the_partner_api_key(api_client: Any, partner_samsung_galaxy: Any) -> None:
    unauthenticated = await api_client.post(f"{BASE_URL}/samsung-galaxy-store", b"{}", content_type="application/json")
    authenticated = await api_client.post(
        f"{BASE_URL}/samsung-galaxy-store",
        json.dumps({"event_type": "purchase", "order_id": "ord-1"}).encode(),
        content_type="application/json",
        headers={"x-api-key": partner_samsung_galaxy.api_key},
    )

    assert unauthenticated.status_code == HTTPStatus.UNAUTHORIZED
    assert authenticated.status_code == HTTPStatus.OK


async def test_another_partners_api_key_cannot_post_a_galaxy_store_delivery(
    api_client: Any, partner_samsung_galaxy: Any, partner_stripe: Any
) -> None:
    response = await api_client.post(
        f"{BASE_URL}/samsung-galaxy-store",
        b"{}",
        content_type="application/json",
        headers={"x-api-key": partner_stripe.api_key},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_a_vindi_delivery_is_recorded_with_its_event_type(api_client: Any, partner_vindi: Any) -> None:
    body = json.dumps({"event": {"id": 42, "type": "bill_paid"}}).encode()

    response = await api_client.post(
        f"{BASE_URL}/vindi", body, content_type="application/json", headers={"x-api-key": partner_vindi.api_key}
    )

    assert response.status_code == HTTPStatus.OK

    succeeded = await _events(WebhookEventStatus.SUCCEEDED)
    assert succeeded[0].details == {"event_id": 42, "event_type": "bill_paid"}


async def test_a_malformed_body_is_a_bad_request_and_is_recorded(api_client: Any, partner_vindi: Any) -> None:
    response = await api_client.post(
        f"{BASE_URL}/vindi", b"not-json", content_type="application/json", headers={"x-api-key": partner_vindi.api_key}
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert len(await _events(WebhookEventStatus.FAILED)) == 1
