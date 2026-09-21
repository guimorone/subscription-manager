from datetime import datetime

from ninja import Field, Schema
from pydantic import EmailStr

from users.models.user_agreement import UserAgreementKind
from users.models.user_identity_document import UserIdentityDocumentType


class AgreementRequest(Schema):
    kind: UserAgreementKind = Field(description="Which agreement was accepted.")
    version: str = Field(min_length=1, description="The version of the document the user accepted.")


class AgreementResponse(Schema):
    kind: str = Field(description="Which agreement was accepted.")
    version: str = Field(description="The version the user accepted.")
    agreed_at: datetime = Field(description="When the acceptance was recorded.")


class AddressRequest(Schema):
    country: str = Field(min_length=2, max_length=2, description="ISO 3166-1 alpha-2 country code.")
    state: str | None = Field(None, description="Required for some countries; validated on save.")
    city: str = Field(min_length=1)
    street: str = Field(min_length=1)
    number: str | None = None
    neighbourhood: str | None = None
    zip_code: str = Field(min_length=1, description="Postcode. Brazilian values are looked up and completed.")


class AddressResponse(Schema):
    country: str
    state: str
    city: str
    street: str
    number: str
    neighbourhood: str
    zip_code: str


class IdentityDocumentRequest(Schema):
    kind: UserIdentityDocumentType = Field(description="Which national identifier this is.")
    identity_code: str = Field(min_length=1, description="Stored encrypted, with a hash for duplicate detection.")


class CredentialResponse(Schema):
    kind: str = Field(description="Which sign-in method this represents.")
    identifier: str = Field(description="The value that identifies the user for this method.")


class UserResponse(Schema):
    id: int
    email: EmailStr | None = Field(None, description="Absent for accounts that only have a phone credential.")
    first_name: str
    last_name: str
    is_active: bool
    is_anonymous: bool = Field(description="True while the account has no credential and no usable password.")
    date_joined: datetime
    last_login: datetime | None = None
    credentials: list[CredentialResponse] = Field(
        default_factory=list, description="Every sign-in method currently attached to the account."
    )
    address: AddressResponse | None = None
    agreements: list[AgreementResponse] = Field(default_factory=list)


class UserCreateRequest(Schema):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str | None = None
    last_name: str | None = None
    agreements: list[AgreementRequest] | None = None
    address: AddressRequest | None = None
    identity_document: IdentityDocumentRequest | None = None


class UserCreateResponse(Schema):
    user: UserResponse
    access_token: str = Field(description="Issued so the client does not have to sign in immediately after signing up.")
    refresh_token: str


class UserUpdateRequest(Schema):
    first_name: str | None = None
    last_name: str | None = None
    agreements: list[AgreementRequest] | None = None
    address: AddressRequest | None = None
    identity_document: IdentityDocumentRequest | None = None


class ChangePasswordRequest(Schema):
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


class ChangeEmailRequest(Schema):
    email: EmailStr


class AvailabilityResponse(Schema):
    available: bool = Field(description="True when the value is free to use.")


class CheckEmailQuery(Schema):
    email: EmailStr = Field(description="The address to check.")


class CheckDocumentQuery(Schema):
    kind: UserIdentityDocumentType = Field(description="Which national identifier this is.")
    identity_code: str = Field(min_length=1, description="The identifier to check.")


class TokenValidationResponse(Schema):
    valid: bool
    user_id: int


class ResetPasswordRequest(Schema):
    email: EmailStr


class ResetPasswordConfirmRequest(Schema):
    email: EmailStr
    token: str = Field(min_length=1, description="The token from the reset email.")
    new_password: str = Field(min_length=8)


class AcceptedResponse(Schema):
    accepted: bool = Field(
        description="Always true. Returned whether or not the address exists, so this is not an existence oracle."
    )


class PhoneUserRequest(Schema):
    msisdn: str = Field(min_length=8, max_length=20, description="Phone identifier; stored in one canonical spelling.")
    carrier_id: int | None = Field(None, description="The carrier's own identifier for the subscriber.")


class PhoneUserResponse(Schema):
    id: int
    msisdn: str = Field(description="The canonical spelling that was stored, which may differ from the input.")


class EmailPasswordCredentialRequest(Schema):
    email: EmailStr
    password: str = Field(min_length=8)
