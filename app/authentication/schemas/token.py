from ninja import Field, Schema
from pydantic import BaseModel


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str


class TokenPairResponse(Schema):
    access_token: str = Field(description="Bearer token for the Authorization header. Short-lived.")
    refresh_token: str = Field(
        description="Token for obtaining a new pair once the access token expires. Rotated on every refresh."
    )
