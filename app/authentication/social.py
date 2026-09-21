from http import HTTPMethod
from typing import Any, Final

import jwt
import structlog
from asgiref.sync import sync_to_async
from constance import config
from django.core.cache import cache

from authentication.schemas import SocialProvider
from utils.exceptions import SocialProviderNotConfigured, SocialTokenInvalid
from utils.http import make_request

logger = structlog.get_logger(__name__)

JWKS_URLS: Final[dict[SocialProvider, str]] = {
    SocialProvider.GOOGLE: "https://www.googleapis.com/oauth2/v3/certs",
    SocialProvider.APPLE: "https://appleid.apple.com/auth/keys",
}
ISSUERS: Final[dict[SocialProvider, tuple[str, ...]]] = {
    SocialProvider.GOOGLE: ("https://accounts.google.com", "accounts.google.com"),
    SocialProvider.APPLE: ("https://appleid.apple.com",),
}
CONSTANCE_KEYS: Final[dict[SocialProvider, str]] = {
    SocialProvider.GOOGLE: "SOCIAL_GOOGLE_CLIENT_IDS",
    SocialProvider.APPLE: "SOCIAL_APPLE_CLIENT_IDS",
}
JWKS_CACHE_SECONDS: Final[int] = 60 * 60
JWKS_CACHE_KEY: Final[str] = "social:jwks:{provider}"


def accepted_client_ids(provider: SocialProvider) -> list[str]:
    """Audience values an identity token may carry, read from Constance so they rotate without a deploy."""
    raw = getattr(config, CONSTANCE_KEYS[provider], "") or ""

    return [line.strip() for line in raw.splitlines() if line.strip()]


def _jwks(provider: SocialProvider, refresh: bool = False) -> dict[str, Any]:
    """The provider's key set, cached in Valkey so every worker shares one copy."""
    cache_key = JWKS_CACHE_KEY.format(provider=provider)
    if not refresh and (cached := cache.get(cache_key)):
        return cached

    document = make_request(HTTPMethod.GET, JWKS_URLS[provider], timeout=10).json()
    cache.set(cache_key, document, JWKS_CACHE_SECONDS)

    return document


def _signing_key(provider: SocialProvider, id_token: str) -> Any:
    kid = jwt.get_unverified_header(id_token).get("kid")
    if not kid:
        raise SocialTokenInvalid()

    for refresh in (False, True):
        for key in _jwks(provider, refresh=refresh).get("keys", []):
            if key.get("kid") == kid:
                return jwt.PyJWK(key).key

    raise SocialTokenInvalid()


def verify_id_token(provider: SocialProvider, id_token: str) -> dict[str, Any]:
    """Verify a provider's identity token against its published keys and our accepted audiences."""
    audiences = accepted_client_ids(provider)
    if not audiences:
        raise SocialProviderNotConfigured()

    try:
        return jwt.decode(
            id_token,
            key=_signing_key(provider, id_token),
            algorithms=["RS256", "ES256"],
            audience=audiences,
            issuer=list(ISSUERS[provider]),
            options={"require": ["exp", "iss", "aud"]},
        )
    except jwt.PyJWTError as error:
        logger.warning("social_token_rejected", provider=str(provider), error=repr(error))

        raise SocialTokenInvalid() from error


async def averify_id_token(provider: SocialProvider, id_token: str) -> dict[str, Any]:
    return await sync_to_async(verify_id_token)(provider, id_token)


def email_from_claims(claims: dict[str, Any]) -> str | None:
    """The verified email, only when the provider asserts it was verified."""
    email = claims.get("email")
    if not email:
        return None

    verified = claims.get("email_verified")
    if verified in (False, "false"):
        return None

    return str(email)
