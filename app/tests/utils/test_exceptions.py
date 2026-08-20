from http import HTTPStatus

import pytest

from utils.exceptions import (
    APIException,
    ActiveSessionsLimitReached,
    ActiveSubscriptionsLimitReached,
    HTTPBadRequestException,
    HTTPConflictException,
    HTTPNotFoundException,
    HTTPUnauthorizedException,
    JWTTokenExpired,
    JWTTokenIsNotValid,
    UserNotActiveException,
)


@pytest.mark.parametrize(
    ("exc_class", "expected_message", "expected_status"),
    [
        (APIException, "An error occurred", HTTPStatus.INTERNAL_SERVER_ERROR),
        (HTTPBadRequestException, "Bad request", HTTPStatus.BAD_REQUEST),
        (HTTPUnauthorizedException, "Unauthorized", HTTPStatus.UNAUTHORIZED),
        (HTTPNotFoundException, "Not found", HTTPStatus.NOT_FOUND),
        (HTTPConflictException, "Resource already exists", HTTPStatus.CONFLICT),
        (JWTTokenExpired, "JWT token has expired", HTTPStatus.UNAUTHORIZED),
        (JWTTokenIsNotValid, "JWT token is not valid", HTTPStatus.UNAUTHORIZED),
        (UserNotActiveException, "User is not active", HTTPStatus.UNAUTHORIZED),
        (ActiveSubscriptionsLimitReached, "Active subscriptions limit reached", HTTPStatus.BAD_REQUEST),
        (ActiveSessionsLimitReached, "Active sessions limit reached", HTTPStatus.BAD_REQUEST),
    ],
)
def test_exception_message_and_status(exc_class: type, expected_message: str, expected_status: HTTPStatus) -> None:
    exc = exc_class()
    assert exc.message == expected_message
    assert exc.status_code == expected_status


def test_api_exception_custom_message_and_status() -> None:
    exc = APIException(message="Custom", status_code=HTTPStatus.BAD_GATEWAY)
    assert exc.message == "Custom"
    assert exc.status_code == HTTPStatus.BAD_GATEWAY
