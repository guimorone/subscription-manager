from http import HTTPStatus

import structlog
from django.http import HttpRequest
from ninja import Query, Router, Status

from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from authentication.service import AuthenticationService
from users.models import User
from users.models.user_identity_document import UserIdentityDocument
from users.schemas import (
    AcceptedResponse,
    AvailabilityResponse,
    ChangeEmailRequest,
    ChangePasswordRequest,
    CheckDocumentQuery,
    CheckEmailQuery,
    EmailPasswordCredentialRequest,
    PhoneUserRequest,
    PhoneUserResponse,
    ResetPasswordConfirmRequest,
    ResetPasswordRequest,
    TokenValidationResponse,
    UserAddressData,
    UserAgreementData,
    UserAgreementResponse,
    UserCreateData,
    UserCreateRequest,
    UserCreateResponse,
    UserIdentityDocumentData,
    UserResponse,
    UserUpdateData,
    UserUpdateRequest,
)
from users.service import UserService

logger = structlog.get_logger(__name__)

router = Router()


def _update_data(payload: UserCreateRequest | UserUpdateRequest) -> UserUpdateData:
    """Map the wire schema onto the service DTO, keeping unset sections as None."""
    return UserUpdateData(
        first_name=getattr(payload, "first_name", None),
        last_name=getattr(payload, "last_name", None),
        agreements=[UserAgreementData(kind=a.kind, version=a.version) for a in payload.agreements]
        if payload.agreements
        else None,
        address=UserAddressData(**payload.address.dict()) if payload.address else None,
        identity_document=UserIdentityDocumentData(**payload.identity_document.dict())
        if payload.identity_document
        else None,
    )


@router.post(
    "",
    auth=None,
    response={HTTPStatus.CREATED: UserCreateResponse, **ERROR_RESPONSES},
    summary="Register an account",
    description="Creates the account and returns a token pair, so the client need not sign in straight afterwards.",
    operation_id="createUser",
)
async def create_user(request: HttpRequest, payload: UserCreateRequest) -> Status[UserCreateResponse]:
    data = UserCreateData(**payload.dict(exclude_none=True, exclude={"agreements", "address", "identity_document"}))
    user = await UserService.create_user(data)

    if payload.agreements or payload.address or payload.identity_document:
        user = await UserService().update_user(user, _update_data(payload))

    tokens = await AuthenticationService.create_tokens_for_user(user)

    return Status(
        HTTPStatus.CREATED,
        UserCreateResponse(
            user=await UserService.build_user_response(user),
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
        ),
    )


@router.get(
    "",
    auth=jwt_bearer,
    response={200: UserResponse, **ERROR_RESPONSES},
    summary="Read the signed-in account",
    operation_id="getUser",
)
async def get_user(request: HttpRequest) -> UserResponse:
    return await UserService.build_user_response(request.auth)


@router.patch(
    "",
    auth=jwt_bearer,
    response={200: UserResponse, **ERROR_RESPONSES},
    summary="Update the signed-in account",
    operation_id="updateUser",
)
async def update_user(request: HttpRequest, payload: UserUpdateRequest) -> UserResponse:
    user = await UserService().update_user(request.auth, _update_data(payload))

    return await UserService.build_user_response(user)


@router.delete(
    "",
    auth=jwt_bearer,
    response={HTTPStatus.NO_CONTENT: None, **ERROR_RESPONSES},
    summary="Close the signed-in account",
    description="Deactivates the account and revokes every session. History is retained rather than deleted.",
    operation_id="deleteUser",
)
async def delete_user(request: HttpRequest) -> Status[None]:
    await UserService.delete_user(request.auth)
    await AuthenticationService.revoke_all_sessions_for_user(request.auth)

    return Status(HTTPStatus.NO_CONTENT, None)


@router.patch(
    "/change-password",
    auth=jwt_bearer,
    response={HTTPStatus.NO_CONTENT: None, **ERROR_RESPONSES},
    summary="Change the password",
    description="Revokes every session afterwards, so other devices must sign in again.",
    operation_id="changePassword",
)
async def change_password(request: HttpRequest, payload: ChangePasswordRequest) -> Status[None]:
    await UserService.change_password(request.auth, payload.old_password, payload.new_password)
    await AuthenticationService.revoke_all_sessions_for_user(request.auth)

    return Status(HTTPStatus.NO_CONTENT, None)


@router.patch(
    "/change-email",
    auth=jwt_bearer,
    response={200: UserResponse, **ERROR_RESPONSES},
    summary="Change the email address",
    operation_id="changeEmail",
)
async def change_email(request: HttpRequest, payload: ChangeEmailRequest) -> UserResponse:
    user = await UserService.change_email(request.auth, payload.email)

    return await UserService.build_user_response(user)


@router.get(
    "/check-email",
    auth=None,
    response={200: AvailabilityResponse, **ERROR_RESPONSES},
    summary="Check whether an email is free",
    operation_id="checkEmail",
)
async def check_email(request: HttpRequest, params: Query[CheckEmailQuery]) -> AvailabilityResponse:
    return AvailabilityResponse(available=await UserService.get_user_by_email(params.email) is None)


@router.get(
    "/check-document",
    auth=None,
    response={200: AvailabilityResponse, **ERROR_RESPONSES},
    summary="Check whether an identity document is free",
    description="Compares against a stored hash, so the document itself is never decrypted.",
    operation_id="checkDocument",
)
async def check_document(request: HttpRequest, params: Query[CheckDocumentQuery]) -> AvailabilityResponse:
    exists = await UserIdentityDocument.does_identity_code_exist(params.identity_code)

    return AvailabilityResponse(available=not exists)


@router.get(
    "/last-agreements",
    auth=jwt_bearer,
    response={200: list[UserAgreementResponse], **ERROR_RESPONSES},
    summary="Read the latest accepted agreement of each kind",
    operation_id="getLastAgreements",
)
async def last_agreements(request: HttpRequest) -> list[UserAgreementResponse]:
    return await UserService.get_last_agreements(request.auth)


@router.get(
    "/validate-token",
    auth=jwt_bearer,
    response={200: TokenValidationResponse, **ERROR_RESPONSES},
    summary="Confirm the bearer token is still usable",
    operation_id="validateToken",
)
async def validate_token(request: HttpRequest) -> TokenValidationResponse:
    return TokenValidationResponse(valid=True, user_id=request.auth.id)


@router.post(
    "/reset-password",
    auth=None,
    response={HTTPStatus.ACCEPTED: AcceptedResponse, **ERROR_RESPONSES},
    summary="Request a password reset",
    description="Always accepted, whether or not the address exists, so it cannot be used to discover accounts.",
    operation_id="requestPasswordReset",
)
async def request_password_reset(request: HttpRequest, payload: ResetPasswordRequest) -> Status[AcceptedResponse]:
    if user := await UserService.get_user_by_email(payload.email):
        token = await UserService.make_password_reset_token(user)
        logger.info("password_reset_requested", user_id=user.id, token_issued=bool(token))

    return Status(HTTPStatus.ACCEPTED, AcceptedResponse(accepted=True))


@router.post(
    "/reset-password/confirm",
    auth=None,
    response={HTTPStatus.NO_CONTENT: None, **ERROR_RESPONSES},
    summary="Complete a password reset",
    operation_id="confirmPasswordReset",
)
async def confirm_password_reset(request: HttpRequest, payload: ResetPasswordConfirmRequest) -> Status[None]:
    await UserService.reset_password(payload.email, payload.token, payload.new_password)

    return Status(HTTPStatus.NO_CONTENT, None)


@router.post(
    "/phone",
    auth=None,
    response={HTTPStatus.CREATED: PhoneUserResponse, **ERROR_RESPONSES},
    summary="Register a phone identifier",
    description="Idempotent: an identifier already known resolves to its existing account, across spellings.",
    operation_id="createPhoneUser",
)
async def create_phone_user(request: HttpRequest, payload: PhoneUserRequest) -> Status[PhoneUserResponse]:
    user = await UserService.create_phone_user(payload.msisdn, payload.carrier_id)
    credential = await UserService.get_phone_credential(user)

    return Status(
        HTTPStatus.CREATED,
        PhoneUserResponse(id=user.id, msisdn=str(credential.msisdn) if credential else payload.msisdn),
    )


@router.post(
    "/credentials/email_password",
    auth=jwt_bearer,
    response={HTTPStatus.CREATED: UserResponse, **ERROR_RESPONSES},
    summary="Attach an email and password to the account",
    description="Gives a phone-only account a second way to sign in, which also makes it no longer anonymous.",
    operation_id="createEmailPasswordCredential",
)
async def create_email_password_credential(
    request: HttpRequest, payload: EmailPasswordCredentialRequest
) -> Status[UserResponse]:
    user: User = await UserService.attach_email_password(request.auth, payload.email, payload.password)

    return Status(HTTPStatus.CREATED, await UserService.build_user_response(user))
