from http import HTTPStatus

import structlog
from django.http import HttpRequest
from ninja import Router, Status

from api.schemas import ERROR_RESPONSES
from api.security import PartnerAPIKeyAuth, jwt_bearer
from api.throttling import login_attempt_guard
from authentication.schemas import (
    DeviceCodeBindRequest,
    DeviceCodeBindResponse,
    DeviceCodeExchangeRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    SocialLoginRequest,
    StoreLoginRequest,
    TokenPairResponse,
)
from authentication.service import AuthenticationService
from authentication.social import averify_id_token, email_from_claims
from partners.models import Partner, PartnerCode
from users.models import User
from users.service import UserService
from utils.exceptions import HTTPNotFoundException, SocialTokenInvalid

logger = structlog.get_logger(__name__)

router = Router()

CTV_PARTNER_CODES = (PartnerCode.VIZIO, PartnerCode.SAMSUNG_TV)

internal_key_auth = PartnerAPIKeyAuth([PartnerCode.INTERNAL])
ctv_key_auth = PartnerAPIKeyAuth(CTV_PARTNER_CODES)


async def _get_or_create_by_email(email: str | None) -> User:
    if email and (existing := await UserService.get_user_by_email(email)):
        return existing

    return await User.objects.acreate_user(email=email)


@router.post(
    "/login",
    auth=None,
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Sign in with an email and password",
    description="Returns a token pair. A wrong email and a wrong password fail identically.",
    operation_id="createSession",
)
async def login(request: HttpRequest, payload: LoginRequest) -> TokenPairResponse:
    await login_attempt_guard.check(payload.email)
    user = await AuthenticationService.authenticate_with_password(payload.email, payload.password)
    tokens = await AuthenticationService.create_tokens_for_user(user)

    return TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post(
    "/login/social",
    auth=None,
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Sign in with a social identity token",
    description="Verifies the provider's token against its published keys, then signs in the matching account.",
    operation_id="createSocialSession",
)
async def login_social(request: HttpRequest, payload: SocialLoginRequest) -> TokenPairResponse:
    claims = await averify_id_token(payload.provider, payload.id_token)
    email = email_from_claims(claims)
    if not email:
        raise SocialTokenInvalid()

    user = await _get_or_create_by_email(email)
    tokens = await AuthenticationService.create_tokens_for_user(user)

    return TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post(
    "/login/vizio",
    auth=PartnerAPIKeyAuth([PartnerCode.VIZIO]),
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Sign in a television from the store wrapper",
    operation_id="createVizioSession",
)
async def login_vizio(request: HttpRequest, payload: StoreLoginRequest) -> TokenPairResponse:
    return await _store_login(payload)


@router.post(
    "/login/samsung_tv",
    auth=PartnerAPIKeyAuth([PartnerCode.SAMSUNG_TV]),
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Sign in a television from the store wrapper",
    operation_id="createSamsungTvSession",
)
async def login_samsung_tv(request: HttpRequest, payload: StoreLoginRequest) -> TokenPairResponse:
    return await _store_login(payload)


@router.post(
    "/login/samsung_galaxy_store",
    auth=PartnerAPIKeyAuth([PartnerCode.SAMSUNG_GALAXY_STORE]),
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Sign in a phone or tablet from the store wrapper",
    operation_id="createSamsungGalaxyStoreSession",
)
async def login_samsung_galaxy_store(request: HttpRequest, payload: StoreLoginRequest) -> TokenPairResponse:
    return await _store_login(payload)


async def _store_login(payload: StoreLoginRequest) -> TokenPairResponse:
    user = await _get_or_create_by_email(payload.email)
    tokens = await AuthenticationService.create_tokens_for_user(user)

    return TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post(
    "/login/device-code",
    auth=[jwt_bearer, internal_key_auth],
    response={HTTPStatus.CREATED: DeviceCodeBindResponse, **ERROR_RESPONSES},
    summary="Bind a device code to the signed-in account",
    description="The account comes from the bearer token, never from the body, so nobody can bind another's session.",
    operation_id="bindDeviceCode",
)
async def bind_device_code(request: HttpRequest, payload: DeviceCodeBindRequest) -> Status[DeviceCodeBindResponse]:
    user = request.auth if isinstance(request.auth, User) else None
    if user is None:
        raise HTTPNotFoundException()

    partner = await Partner.objects.filter(code=payload.partner, is_active=True).afirst()
    device_code = await AuthenticationService.get_or_create_device_code(payload.device_code, partner)
    await AuthenticationService.create_tokens_for_device_code(str(device_code.code), user, partner)
    logger.info("device_code_bound", partner_label=payload.partner)

    return Status(HTTPStatus.CREATED, DeviceCodeBindResponse(device_code=str(device_code.code), expires_at=None))


@router.post(
    "/login/device-code/exchange",
    auth=ctv_key_auth,
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Exchange a bound device code for a token pair",
    description="Polled by the device. Returns 404 until the code has been bound by a signed-in account.",
    operation_id="exchangeDeviceCode",
)
async def exchange_device_code(request: HttpRequest, payload: DeviceCodeExchangeRequest) -> TokenPairResponse:
    device_code = await AuthenticationService.get_device_code_session(payload.device_code)
    if device_code is None or device_code.jwt_session is None:
        raise HTTPNotFoundException()

    tokens = await AuthenticationService.create_tokens_for_device_code(payload.device_code, device_code.jwt_session.user)

    return TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post(
    "/anonymous",
    auth=None,
    response={HTTPStatus.CREATED: TokenPairResponse, **ERROR_RESPONSES},
    summary="Create an anonymous session",
    description="Creates an account with no email and no usable password, for browsing before signing up.",
    operation_id="createAnonymousSession",
)
async def create_anonymous_session(request: HttpRequest) -> Status[TokenPairResponse]:
    user = await UserService.create_anonymous_user()
    tokens = await AuthenticationService.create_tokens_for_user(user)

    return Status(
        HTTPStatus.CREATED, TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)
    )


@router.post(
    "/refresh",
    auth=None,
    response={200: TokenPairResponse, **ERROR_RESPONSES},
    summary="Exchange a refresh token for a new pair",
    operation_id="refreshSession",
)
async def refresh_session(request: HttpRequest, payload: RefreshRequest) -> TokenPairResponse:
    tokens = await AuthenticationService.refresh(payload.refresh_token)

    return TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post(
    "/logout",
    auth=None,
    response={HTTPStatus.NO_CONTENT: None, **ERROR_RESPONSES},
    summary="Revoke a session",
    description="Always succeeds, so a client can clear its own state even when the token is already invalid.",
    operation_id="revokeSession",
)
async def logout(request: HttpRequest, payload: LogoutRequest) -> Status[None]:
    await AuthenticationService.revoke_token(payload.refresh_token)

    return Status(HTTPStatus.NO_CONTENT, None)
