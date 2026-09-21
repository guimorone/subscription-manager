from typing import Any

from partners.models import SamsungGalaxyStorePartner
from utils.exceptions import ProviderNotImplemented


class SamsungGalaxyStoreClient:
    """Stubbed. Calls api_base_url with the service account id and the partner's key pair."""

    def __init__(self, partner: SamsungGalaxyStorePartner) -> None:
        self.partner = partner

    async def verify_purchase(self, purchase_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def get_subscription(self, subscription_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def cancel_subscription(self, subscription_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()
