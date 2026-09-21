from dataclasses import dataclass
from enum import StrEnum
from http import HTTPStatus

from utils import messages


class ErrorCode(StrEnum):
    BAD_REQUEST = "bad_request"
    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    VALIDATION_ERROR = "validation_error"
    RATE_LIMITED = "rate_limited"
    INTERNAL_ERROR = "internal_error"
    BAD_GATEWAY = "bad_gateway"


class ErrorReason(StrEnum):
    INVALID_CREDENTIALS = "invalid_credentials"
    SOCIAL_PROVIDER_NOT_CONFIGURED = "social_provider_not_configured"
    SOCIAL_TOKEN_INVALID = "social_token_invalid"
    TOKEN_EXPIRED = "token_expired"
    TOKEN_INVALID = "token_invalid"
    USER_NOT_ACTIVE = "user_not_active"
    ACTIVE_SESSIONS_LIMIT_REACHED = "active_sessions_limit_reached"
    ACTIVE_SUBSCRIPTIONS_LIMIT_REACHED = "active_subscriptions_limit_reached"
    MALFORMED_LANGUAGE_HEADER = "malformed_language_header"
    MISSING_VIEWER_COUNTRY = "missing_viewer_country"
    EMAIL_ALREADY_TAKEN = "email_already_taken"
    IDENTITY_CODE_ALREADY_EXISTS = "identity_code_already_exists"
    CHARACTER_NOT_FOUND = "character_not_found"
    COUPON_REGION_MISMATCH = "coupon_region_mismatch"
    ALREADY_SUBSCRIBED = "already_subscribed"
    PROVIDER_NOT_IMPLEMENTED = "provider_not_implemented"


@dataclass(frozen=True, slots=True)
class ErrorIssue:
    field: str
    code: str
    message: str


class APIException(Exception):
    message: str = messages.UNEXPECTED_ERROR
    status_code: HTTPStatus = HTTPStatus.INTERNAL_SERVER_ERROR
    code: ErrorCode = ErrorCode.INTERNAL_ERROR
    reason: ErrorReason | None = None

    def __init__(
        self,
        message: str | None = None,
        status_code: HTTPStatus | None = None,
        code: ErrorCode | None = None,
        reason: ErrorReason | None = None,
        issues: tuple[ErrorIssue, ...] = (),
    ) -> None:
        self.message = message or self.message
        self.status_code = status_code or self.status_code
        self.code = code or self.code
        self.reason = reason or self.reason
        self.issues = issues
        super().__init__(self.message)


class HTTPBadRequestException(APIException):
    message = messages.BAD_REQUEST
    status_code = HTTPStatus.BAD_REQUEST
    code = ErrorCode.BAD_REQUEST


class HTTPUnauthorizedException(APIException):
    message = messages.UNAUTHORIZED
    status_code = HTTPStatus.UNAUTHORIZED
    code = ErrorCode.UNAUTHORIZED


class HTTPForbiddenException(APIException):
    message = messages.FORBIDDEN
    status_code = HTTPStatus.FORBIDDEN
    code = ErrorCode.FORBIDDEN


class HTTPNotFoundException(APIException):
    message = messages.NOT_FOUND
    status_code = HTTPStatus.NOT_FOUND
    code = ErrorCode.NOT_FOUND


class HTTPConflictException(APIException):
    message = messages.CONFLICT
    status_code = HTTPStatus.CONFLICT
    code = ErrorCode.CONFLICT


class HTTPUnprocessableEntityException(APIException):
    message = messages.VALIDATION_FAILED
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = ErrorCode.VALIDATION_ERROR


class HTTPTooManyRequestsException(APIException):
    message = messages.RATE_LIMITED
    status_code = HTTPStatus.TOO_MANY_REQUESTS
    code = ErrorCode.RATE_LIMITED


class MalformedLanguageHeader(HTTPBadRequestException):
    message = messages.MALFORMED_LANGUAGE_HEADER
    reason = ErrorReason.MALFORMED_LANGUAGE_HEADER


class MissingViewerCountry(HTTPBadRequestException):
    message = messages.MISSING_VIEWER_COUNTRY
    reason = ErrorReason.MISSING_VIEWER_COUNTRY


class InvalidCredentials(HTTPUnauthorizedException):
    message = messages.INVALID_CREDENTIALS
    reason = ErrorReason.INVALID_CREDENTIALS


class SocialProviderNotConfigured(HTTPBadRequestException):
    message = messages.SOCIAL_PROVIDER_NOT_CONFIGURED
    reason = ErrorReason.SOCIAL_PROVIDER_NOT_CONFIGURED


class SocialTokenInvalid(HTTPUnauthorizedException):
    message = messages.SOCIAL_TOKEN_INVALID
    reason = ErrorReason.SOCIAL_TOKEN_INVALID


class JWTTokenExpired(HTTPUnauthorizedException):
    message = messages.JWT_TOKEN_EXPIRED
    reason = ErrorReason.TOKEN_EXPIRED


class JWTTokenIsNotValid(HTTPUnauthorizedException):
    message = messages.JWT_TOKEN_INVALID
    reason = ErrorReason.TOKEN_INVALID


class UserNotActiveException(HTTPUnauthorizedException):
    message = messages.USER_NOT_ACTIVE
    reason = ErrorReason.USER_NOT_ACTIVE


class ActiveSubscriptionsLimitReached(HTTPBadRequestException):
    message = messages.ACTIVE_SUBSCRIPTIONS_LIMIT_REACHED
    reason = ErrorReason.ACTIVE_SUBSCRIPTIONS_LIMIT_REACHED


class ActiveSessionsLimitReached(HTTPBadRequestException):
    message = messages.ACTIVE_SESSIONS_LIMIT_REACHED
    reason = ErrorReason.ACTIVE_SESSIONS_LIMIT_REACHED


class AlreadySubscribed(HTTPConflictException):
    message = messages.ALREADY_SUBSCRIBED
    reason = ErrorReason.ALREADY_SUBSCRIBED


class HTTPBadGatewayException(APIException):
    message = messages.UNEXPECTED_ERROR
    status_code = HTTPStatus.BAD_GATEWAY
    code = ErrorCode.BAD_GATEWAY


class ProviderNotImplemented(HTTPBadGatewayException):
    """Raised by a stubbed provider client so a caller can tell 'not built yet' from 'the provider refused'."""

    message = messages.PROVIDER_NOT_IMPLEMENTED
    reason = ErrorReason.PROVIDER_NOT_IMPLEMENTED
