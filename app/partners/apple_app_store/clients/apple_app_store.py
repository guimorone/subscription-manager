from typing import Any

from partners.models import AppleAppStorePartner
from utils.exceptions import ProviderNotImplemented


class AppleAppStoreClient:
    """Stubbed. Signing needs the partner's private key, issuer id and key id, all already on the model."""

    def __init__(self, partner: AppleAppStorePartner) -> None:
        self.partner = partner

    async def verify_transaction(self, transaction_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def get_subscription_statuses(self, original_transaction_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def get_transaction_history(self, original_transaction_id: str) -> list[dict[str, Any]]:
        raise ProviderNotImplemented()
