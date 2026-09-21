from collections.abc import Sequence
from http import HTTPStatus
from typing import Any

import structlog
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404, HttpRequest, HttpResponse
from ninja import NinjaAPI
from ninja.errors import AuthenticationError, HttpError, ValidationError

from utils import messages
from utils.config import config
from utils.exceptions import APIException, ErrorCode, ErrorIssue, ErrorReason

logger = structlog.get_logger(__name__)

STATUS_TO_CODE: dict[int, ErrorCode] = {
    400: ErrorCode.BAD_REQUEST,
    401: ErrorCode.UNAUTHORIZED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    409: ErrorCode.CONFLICT,
    422: ErrorCode.VALIDATION_ERROR,
    429: ErrorCode.RATE_LIMITED,
}


def correlation_id() -> str:
    """The request id bound for this request, echoed back so a caller can quote it in a report."""
    return str(structlog.contextvars.get_contextvars().get("request_id", ""))


def error_body(
    code: ErrorCode,
    message: str,
    reason: ErrorReason | None = None,
    issues: Sequence[ErrorIssue] = (),
) -> dict[str, Any]:
    return {
        "error": {
            "code": str(code),
            "reason": str(reason) if reason else None,
            "message": message,
            "issues": [{"field": issue.field, "code": issue.code, "message": issue.message} for issue in issues],
            "request_id": correlation_id(),
        }
    }


def respond(
    api: NinjaAPI,
    request: HttpRequest,
    status: int,
    code: ErrorCode,
    message: str,
    reason: ErrorReason | None = None,
    issues: Sequence[ErrorIssue] = (),
) -> HttpResponse:
    """Single exit point for every non-2xx response, so shape and logging can never diverge."""
    logger.warning(
        "api_request_rejected",
        status=status,
        code=str(code),
        reason=str(reason) if reason else None,
        fields=[issue.field for issue in issues],
    )

    return api.create_response(request, error_body(code, message, reason, issues), status=status)


def issues_from_ninja(exc: ValidationError) -> tuple[ErrorIssue, ...]:
    return tuple(
        ErrorIssue(
            field=".".join(str(part) for part in error.get("loc", ())),
            code=str(error.get("type", "invalid")),
            message=str(error.get("msg", "")),
        )
        for error in exc.errors
    )


def issues_from_django(exc: DjangoValidationError) -> tuple[ErrorIssue, ...]:
    if hasattr(exc, "error_dict"):
        return tuple(
            ErrorIssue(field=field, code="invalid", message=message)
            for field, error_messages in exc.message_dict.items()
            for message in error_messages
        )

    return tuple(ErrorIssue(field="", code="invalid", message=message) for message in exc.messages)


def register_exception_handlers(api: NinjaAPI) -> None:
    """Map every failure mode onto one envelope. Must run before any router is registered."""

    @api.exception_handler(APIException)
    def handle_api_exception(request: HttpRequest, exc: APIException) -> HttpResponse:
        return respond(api, request, exc.status_code, exc.code, exc.message, exc.reason, exc.issues)

    @api.exception_handler(ValidationError)
    def handle_ninja_validation(request: HttpRequest, exc: ValidationError) -> HttpResponse:
        return respond(
            api,
            request,
            HTTPStatus.UNPROCESSABLE_ENTITY,
            ErrorCode.VALIDATION_ERROR,
            messages.VALIDATION_FAILED,
            None,
            issues_from_ninja(exc),
        )

    @api.exception_handler(DjangoValidationError)
    def handle_django_validation(request: HttpRequest, exc: DjangoValidationError) -> HttpResponse:
        return respond(
            api,
            request,
            HTTPStatus.UNPROCESSABLE_ENTITY,
            ErrorCode.VALIDATION_ERROR,
            messages.VALIDATION_FAILED,
            None,
            issues_from_django(exc),
        )

    @api.exception_handler(AuthenticationError)
    def handle_authentication_error(request: HttpRequest, _exc: AuthenticationError) -> HttpResponse:
        return respond(api, request, HTTPStatus.UNAUTHORIZED, ErrorCode.UNAUTHORIZED, messages.UNAUTHORIZED)

    @api.exception_handler(Http404)
    def handle_not_found(request: HttpRequest, _exc: Http404) -> HttpResponse:
        return respond(api, request, HTTPStatus.NOT_FOUND, ErrorCode.NOT_FOUND, messages.NOT_FOUND)

    @api.exception_handler(HttpError)
    def handle_http_error(request: HttpRequest, exc: HttpError) -> HttpResponse:
        code = STATUS_TO_CODE.get(exc.status_code, ErrorCode.INTERNAL_ERROR)

        return respond(api, request, exc.status_code, code, str(exc))

    @api.exception_handler(Exception)
    def handle_unexpected(request: HttpRequest, exc: Exception) -> HttpResponse:
        logger.exception("api_request_failed", error=repr(exc))
        body = error_body(ErrorCode.INTERNAL_ERROR, messages.INTERNAL_ERROR)
        if config.environment == "local":
            body["error"]["debug"] = repr(exc)

        return api.create_response(request, body, status=HTTPStatus.INTERNAL_SERVER_ERROR)
