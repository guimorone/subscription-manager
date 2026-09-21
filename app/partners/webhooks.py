from __future__ import annotations

import hmac
import json
from types import TracebackType
from typing import Any, Final, Literal

import structlog
from ninja import Field, Schema

from partners.models import Partner, PartnerCode, WebhookEvent, WebhookEventStatus
from utils.exceptions import HTTPBadRequestException, HTTPUnauthorizedException

STRIPE_SIGNATURE_HEADER: Final[str] = "Stripe-Signature"
SHA1: Final[str] = "sha1"
SHA256: Final[str] = "sha256"

logger = structlog.get_logger(__name__)


class WebhookAck(Schema):
    received: bool = Field(description="Always true. A 2xx means the delivery was accepted, not that it changed state.")


class WebhookDelivery:
    """Records the delivery on both the success and failure paths, swallowing its own telemetry failures."""

    def __init__(self, partner_code: PartnerCode) -> None:
        self.partner_code = partner_code
        self.partner: Partner | None = None
        self.details: dict[str, Any] = {}

    async def __aenter__(self) -> WebhookDelivery:
        return self

    async def __aexit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None
    ) -> Literal[False]:
        if exc is None:
            await self._record(WebhookEventStatus.SUCCEEDED, "")
        else:
            logger.warning("webhook_rejected", partner_code=str(self.partner_code), error=str(exc), **self.details)
            await self._record(WebhookEventStatus.FAILED, str(exc))

        return False

    def bind(self, partner: Partner | None) -> None:
        self.partner = partner

    def describe(self, **fields: Any) -> None:
        self.details.update({key: value for key, value in fields.items() if value is not None})

    async def _record(self, status: WebhookEventStatus, error_message: str) -> None:
        try:
            await WebhookEvent.objects.acreate(
                partner=self.partner,
                partner_code=str(self.partner_code),
                status=status,
                error_message=error_message,
                details=self.details,
            )
        except Exception:
            logger.warning("webhook_event_not_recorded", partner_code=str(self.partner_code))


async def resolve_partner[PartnerT: Partner](model: type[PartnerT], code: PartnerCode) -> PartnerT:
    partner = await model.objects.filter(code=code, is_active=True).afirst()
    if partner is None:
        raise HTTPUnauthorizedException()

    return partner


def parse_json(body: bytes) -> dict[str, Any]:
    """Parsed only after the signature is checked, because the signature covers the literal bytes."""
    try:
        payload = json.loads(body or b"{}")
    except ValueError as error:
        raise HTTPBadRequestException() from error

    if not isinstance(payload, dict):
        raise HTTPBadRequestException()

    return payload


def _digest(body: bytes, secret: str, algorithm: str) -> str:
    return hmac.new(secret.encode("utf-8"), body, algorithm).hexdigest()


def verify_hmac(body: bytes, secret: str, provided: str | None, algorithm: str = SHA256) -> None:
    """Compares the hex digest of the literal request bytes. A missing secret rejects rather than passes."""
    if not secret or not provided:
        raise HTTPUnauthorizedException()

    if not hmac.compare_digest(_digest(body, secret, algorithm), provided.strip().lower()):
        raise HTTPUnauthorizedException()


def sign_hmac_sha1(challenge: str, secret: str) -> str:
    if not secret:
        raise HTTPUnauthorizedException()

    return _digest(challenge.encode("utf-8"), secret, SHA1)


def verify_stripe_signature(body: bytes, secret: str, header: str | None) -> None:
    """Stripe signs `<timestamp>.<body>`, so the timestamp has to be taken from the header it also signs."""
    if not secret or not header:
        raise HTTPUnauthorizedException()

    parts = dict(
        part.split("=", 1) for part in (segment.strip() for segment in header.split(",")) if part.count("=") >= 1
    )
    timestamp = parts.get("t")
    signature = parts.get("v1")
    if not timestamp or not signature:
        raise HTTPUnauthorizedException()

    expected = _digest(f"{timestamp}.".encode() + body, secret, SHA256)
    if not hmac.compare_digest(expected, signature.strip().lower()):
        raise HTTPUnauthorizedException()
