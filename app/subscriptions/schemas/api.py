from datetime import datetime
from decimal import Decimal
from uuid import UUID

from ninja import Field, Schema


class SubscriptionStatusApiResponse(Schema):
    uuid: UUID
    status: str = Field(description="The stored lifecycle state.")
    partner: str = Field(description="Which integration the subscription belongs to.")
    sku: str = Field(description="The partner's own product identifier for this subscription.")
    created_at: datetime
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    has_access: bool = Field(description="Whether the subscription currently grants access.")
    is_trial: bool
    is_auto_renewing: bool
    is_churned: bool


class BillingHistoryRow(Schema):
    id: int
    starts_at: datetime
    ends_at: datetime
    generated_for: str = Field(description="Which kind of period this was.")
    transaction_id: str | None = None
    amount_value: Decimal | None = Field(None, description="Charged amount in major units, when one was recorded.")
    currency_code: str | None = None


class BillingHistoryResponse(Schema):
    rows: list[BillingHistoryRow]
    page: int
    limit: int
    has_more: bool = Field(description="Exact, because the server over-fetches one row rather than counting.")


class CancelSubscriptionResponse(Schema):
    uuid: UUID
    status: str = Field(description="The state after cancelling renewal.")
