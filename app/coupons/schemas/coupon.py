from datetime import datetime
from uuid import UUID

from ninja import Field, Schema


class CouponResponse(Schema):
    code: str
    campaign_name: str = Field(description="The campaign this code belongs to.")
    campaign_partner: str = Field(description="Which integration fulfils the campaign.")
    current_redemptions: int
    max_redemptions: int
    start_date: datetime | None = None
    expiration_date: datetime | None = None
    can_redeem: bool = Field(description="Whether the code is usable right now, before any region check is applied.")


class CouponCheckRequest(Schema):
    code: str = Field(min_length=1, description="The coupon code to validate.")


class RedeemRequest(Schema):
    code: str = Field(min_length=1, description="The coupon code to redeem.")


class StripeRedeemRequest(RedeemRequest):
    stripe_subscription_id: str = Field(min_length=1)
    stripe_subscription_status: str = Field(min_length=1)


class MinuRedeemRequest(RedeemRequest):
    minu_user_identity: str = Field(min_length=1, description="The partner's identifier for the buyer.")
    minu_product_id: str = Field(min_length=1)


class RedemptionResponse(Schema):
    code: str
    subscription_uuid: UUID = Field(description="The subscription the redemption created.")
    status: str
    redeemed_at: datetime
