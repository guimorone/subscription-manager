from typing import Any

from partners.models import StripePartner
from utils.exceptions import ProviderNotImplemented


class StripeClient:
    """Stubbed. Every method raises, so a purchase route can never appear to succeed without a provider call."""

    def __init__(self, partner: StripePartner) -> None:
        self.partner = partner

    async def create_setup_intent(self, customer_id: str | None) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def confirm_setup_intent(self, setup_intent_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def create_customer(self, email: str, name: str | None = None) -> str:
        raise ProviderNotImplemented()

    async def create_subscription(
        self, customer_id: str, price_id: str, coupon_code: str | None = None
    ) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def get_price(self, price_id: str) -> dict[str, Any]:
        raise ProviderNotImplemented()

    async def get_coupon(self, coupon_code: str) -> dict[str, Any]:
        raise ProviderNotImplemented()
