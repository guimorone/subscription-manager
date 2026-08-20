from utils.exceptions import HTTPConflictException


class UserAlreadyExistsError(HTTPConflictException):
    message = "Email already taken"


class IdentityCodeAlreadyExistsError(HTTPConflictException):
    message = "Identity code already exists"
