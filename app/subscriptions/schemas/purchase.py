from uuid import UUID

from ninja import Field, Schema


class SetupIntentResponse(Schema):
    setup_intent_id: str
    client_secret: str = Field(description="Handed to the client SDK. Never logged.")


class CustomerResponse(Schema):
    customer_id: str = Field(description="The provider's own customer identifier, stored as a user credential.")


class PriceResponse(Schema):
    price_id: str
    amount: int = Field(description="Smallest currency unit, as the provider reports it.")
    currency: str
    interval: str | None = None


class CouponValidationResponse(Schema):
    code: str
    valid: bool
    percent_off: float | None = None
    amount_off: int | None = None


class StripeSetupConfirmRequest(Schema):
    setup_intent_id: str = Field(min_length=1)


class StripeSubscribeRequest(Schema):
    price_id: str = Field(min_length=1)
    payment_method_id: str | None = None
    coupon_code: str | None = None


class StripeCouponQuery(Schema):
    code: str = Field(min_length=1)


class StripePriceQuery(Schema):
    price_id: str = Field(min_length=1)


class CancelRequest(Schema):
    subscription_uuid: UUID = Field(description="Our own subscription uuid, never the provider's identifier.")


class AppleSubscribeRequest(Schema):
    transaction_id: str = Field(min_length=1, description="Original transaction id from the signed receipt.")


class AppleRestoreRequest(Schema):
    original_transaction_id: str = Field(min_length=1)


class GoogleSubscribeRequest(Schema):
    purchase_token: str = Field(min_length=1)
    product_id: str = Field(min_length=1)


class GoogleRestoreRequest(Schema):
    purchase_token: str = Field(min_length=1)


class GalaxyStoreSubscribeRequest(Schema):
    purchase_id: str = Field(min_length=1)


class GalaxyStoreRestoreRequest(Schema):
    subscription_id: str = Field(min_length=1)


class RokuSubscribeRequest(Schema):
    channel_id: str = Field(min_length=1)
    transaction_id: str = Field(min_length=1)


class VindiCreateUserRequest(Schema):
    email: str = Field(min_length=3)
    name: str | None = None


class VindiSubscribeRequest(Schema):
    plan_code: str = Field(min_length=1)
    customer_id: str | None = None
