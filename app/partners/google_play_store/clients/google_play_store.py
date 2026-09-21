from typing import Any

from partners.models import GooglePlayStorePartner
from utils.exceptions import ProviderNotImplemented


class GooglePlayStoreClient:
    """Stubbed. Authenticates with the partner's service account credentials and application package name."""

    def __init__(self, partner: GooglePlayStorePartner) -> None:
        self.partner = partner

    async def get_subscription_purchase(self, purchase_token: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def acknowledge_purchase(self, purchase_token: str, product_id: str) -> None:
        raise ProviderNotImplemented()

    async def cancel_subscription(self, purchase_token: str, product_id: str) -> None:
        raise ProviderNotImplemented()
