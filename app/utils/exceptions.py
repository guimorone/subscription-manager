from http import HTTPStatus


class APIException(Exception):
    message: str = "An error occurred"
    status_code: HTTPStatus = HTTPStatus.INTERNAL_SERVER_ERROR

    def __init__(self, message: str | None = None, status_code: HTTPStatus | None = None) -> None:
        self.message = message or self.message
        self.status_code = status_code or self.status_code
        super().__init__(self.message)


class HTTPBadRequestException(APIException):
    message = "Bad request"
    status_code = HTTPStatus.BAD_REQUEST


class HTTPUnauthorizedException(APIException):
    message = "Unauthorized"
    status_code = HTTPStatus.UNAUTHORIZED


class HTTPNotFoundException(APIException):
    message = "Not found"
    status_code = HTTPStatus.NOT_FOUND


class HTTPConflictException(APIException):
    message = "Resource already exists"
    status_code = HTTPStatus.CONFLICT


class JWTTokenExpired(HTTPUnauthorizedException):
    message = "JWT token has expired"


class JWTTokenIsNotValid(HTTPUnauthorizedException):
    message = "JWT token is not valid"


class UserNotActiveException(HTTPUnauthorizedException):
    message = "User is not active"


class ActiveSubscriptionsLimitReached(HTTPBadRequestException):
    message = "Active subscriptions limit reached"


class ActiveSessionsLimitReached(HTTPBadRequestException):
    message = "Active sessions limit reached"
