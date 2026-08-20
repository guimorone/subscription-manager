from datetime import datetime

from pydantic import BaseModel, ConfigDict

from users.models.user_agreement import UserAgreementKind
from users.models.user_identity_document import UserIdentityDocumentType


class UserAgreementData(BaseModel):
    kind: UserAgreementKind
    version: str


class UserAgreementResponse(BaseModel):
    kind: UserAgreementKind
    version: str
    agreed_at: datetime


class UserAddressData(BaseModel):
    country: str
    state: str | None = None
    city: str
    street: str
    number: str | None = None
    neighbourhood: str | None = None
    zip_code: str


class UserIdentityDocumentData(BaseModel):
    kind: UserIdentityDocumentType
    identity_code: str


class UserCreateData(BaseModel):
    model_config = ConfigDict(extra="allow")

    email: str
    first_name: str | None = None
    last_name: str | None = None


class UserUpdateData(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    agreements: list[UserAgreementData] | None = None
    address: UserAddressData | None = None
    identity_document: UserIdentityDocumentData | None = None
