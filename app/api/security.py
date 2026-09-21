import secrets
from collections.abc import Iterable
from typing import Final

from django.http import HttpRequest
from ninja.security import APIKeyHeader, HttpBasicAuth, HttpBearer

from authentication.service import AuthenticationService
from partners.models import Partner, PartnerCode
from users.models import User

API_KEY_HEADER: Final[str] = "x-api-key"
_DECOY: Final[str] = secrets.token_urlsafe(32)


def constant_time_equal(left: str | None, right: str | None) -> bool:
    """Constant-time compare that tolerates non-ASCII values and missing operands."""
    if left is None or right is None:
        return False

    return secrets.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


async def jwt_auth(request: HttpRequest) -> User | None:
    auth_value = request.headers.get("Authorization")
    if not auth_value:
        return None

    parts = auth_value.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None

    return await AuthenticationService.get_user_by_token(parts[1])


class JWTAuth(HttpBearer):
    """Customer bearer auth. Returns None so ninja raises its own 401 rather than leaking detail."""

    async def authenticate(self, request: HttpRequest, token: str) -> User | None:
        user = await AuthenticationService.get_user_by_token(token)
        if user is None or not user.is_active:
            return None

        return user


class PartnerAPIKeyAuth(APIKeyHeader):
    """Inbound api-key auth against Partner.api_key, optionally narrowed to specific partner codes."""

    param_name = API_KEY_HEADER

    def __init__(self, codes: Iterable[PartnerCode | str] | None = None) -> None:
        self.codes: tuple[str, ...] = tuple(str(code) for code in codes) if codes else ()
        super().__init__()

    async def authenticate(self, request: HttpRequest, key: str | None) -> Partner | None:
        if not key:
            return None

        partner = await Partner.aby_api_key(key, self.codes or None)
        if partner is None:
            constant_time_equal(_DECOY, key)

            return None

        if not constant_time_equal(partner.api_key, key):
            return None

        return partner


class PartnerBasicAuth(HttpBasicAuth):
    """HTTP Basic auth against a partner subclass's own username and password columns."""

    def __init__(self, model: type[Partner], code: PartnerCode) -> None:
        self.model = model
        self.code = code
        super().__init__()

    async def authenticate(self, request: HttpRequest, username: str, password: str) -> Partner | None:
        if not username or not password:
            return None

        partner = await self.model.objects.filter(code=self.code, is_active=True, username=username).afirst()
        if partner is None:
            constant_time_equal(_DECOY, password)

            return None

        if not constant_time_equal(partner.password, password):
            return None

        return partner


jwt_bearer = JWTAuth()
partner_api_key = PartnerAPIKeyAuth()
