from datetime import datetime
from enum import StrEnum

from ninja import Field, Schema
from pydantic import EmailStr


class SocialProvider(StrEnum):
    GOOGLE = "google"
    APPLE = "apple"


class LoginRequest(Schema):
    email: EmailStr = Field(description="The account's email address.")
    password: str = Field(min_length=1, description="The account's password.")


class SocialLoginRequest(Schema):
    provider: SocialProvider = Field(description="Which identity provider issued the token.")
    id_token: str = Field(min_length=1, description="The provider's signed identity token, verified against its keys.")


class StoreLoginRequest(Schema):
    customer_id: str = Field(min_length=1, description="The store's own identifier for this customer.")
    email: EmailStr | None = Field(None, description="Optional email to attach when the account is created.")


class RefreshRequest(Schema):
    refresh_token: str = Field(min_length=1, description="The refresh token issued alongside the last access token.")


class LogoutRequest(Schema):
    refresh_token: str = Field(min_length=1, description="The refresh token whose session should be revoked.")


class AnonymousSessionRequest(Schema):
    pass


class DeviceCodeBindRequest(Schema):
    device_code: str = Field(description="The code displayed by the device, as a UUID.")
    partner: str = Field(
        min_length=1,
        description="Free-form audit label naming the device platform. Not validated against the partner codes.",
    )


class DeviceCodeBindResponse(Schema):
    device_code: str = Field(description="The code that is now bound to the authenticated account.")
    expires_at: datetime | None = Field(None, description="When the binding lapses, or null when it does not expire.")


class DeviceCodeExchangeRequest(Schema):
    device_code: str = Field(description="The code the device is polling with, as a UUID.")
