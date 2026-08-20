from datetime import datetime
from uuid import UUID

from djmoney.money import Money
from pydantic import BaseModel, ConfigDict

from partners.models import Partner
from users.models import User


class SubscriptionData(BaseModel):
    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    user: User
    partner: Partner
    status: str | None = None


class PeriodData(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    starts_at: datetime
    ends_at: datetime
    transaction_id: str | None = None
    amount: Money | None = None


class SubscriptionStatusResponse(BaseModel):
    status: str
    created_at: datetime
    starts_at: datetime | None
    expires_at: datetime | None
    has_access: bool
    is_trial: bool
    is_auto_renewing: bool
    is_churned: bool
    sku: str
    partner: str
    uuid: UUID
