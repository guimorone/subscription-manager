from typing import Any

from partners.models import RokuPartner, RokuPartnerChannelApiKeys
from utils.exceptions import ProviderNotImplemented


class RokuClient:
    """Stubbed. Keyed per channel, so the channel row carries the outbound api key rather than the partner."""

    def __init__(self, partner: RokuPartner, channel: RokuPartnerChannelApiKeys) -> None:
        self.partner = partner
        self.channel = channel

    async def verify_transaction(self, transaction_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def cancel_subscription(self, transaction_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()
