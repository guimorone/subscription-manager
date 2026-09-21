from typing import Any

from partners.models import VindiPartner
from utils.exceptions import ProviderNotImplemented


class VindiClient:
    """Stubbed. api_token is an outbound credential despite the name; api_key is our own inbound one."""

    def __init__(self, partner: VindiPartner) -> None:
        self.partner = partner

    async def create_customer(self, email: str, name: str | None = None) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def create_subscription(self, customer_id: str, plan_code: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def cancel_subscription(self, subscription_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()
