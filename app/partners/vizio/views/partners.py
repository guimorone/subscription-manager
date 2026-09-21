from django.http import HttpRequest
from ninja import Field, Router, Schema

from api.schemas import ERROR_RESPONSES
from api.security import PartnerAPIKeyAuth
from partners.models import PartnerCode, VizioPartner
from partners.webhooks import resolve_partner, sign_hmac_sha1

router = Router()

vizio_api_key = PartnerAPIKeyAuth([PartnerCode.VIZIO])


class SignChallengeRequest(Schema):
    challenge: str = Field(min_length=1, description="Opaque value issued by the device.")


class SignChallengeResponse(Schema):
    signed_challenge: str = Field(description="Hex HMAC-SHA1 of the challenge. The provider specifies SHA1, not 256.")


@router.post(
    "/sign-challenge",
    auth=vizio_api_key,
    response={200: SignChallengeResponse, **ERROR_RESPONSES},
    summary="Sign a Vizio challenge",
    description="Uses the app key secret, which never leaves the server; only the digest is returned.",
    operation_id="signVizioChallenge",
)
async def sign_challenge(request: HttpRequest, payload: SignChallengeRequest) -> SignChallengeResponse:
    partner = await resolve_partner(VizioPartner, PartnerCode.VIZIO)

    return SignChallengeResponse(signed_challenge=sign_hmac_sha1(payload.challenge, partner.app_key_secret))
