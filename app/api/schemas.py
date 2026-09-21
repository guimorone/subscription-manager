from ninja import Field, Schema


class ErrorIssueSchema(Schema):
    field: str = Field(description="Dotted path to the rejected value, for example body.email or query.limit.")
    code: str = Field(description="Stable machine-readable reason this particular value was rejected.")
    message: str = Field(description="Human-readable explanation for this field. Do not branch on it.")


class ErrorBody(Schema):
    code: str = Field(description="Stable machine-readable error class. This is the value to branch on.")
    reason: str | None = Field(
        None, description="Finer-grained cause within the code, when one applies. Also safe to branch on."
    )
    message: str = Field(
        description="Human-readable explanation, intended for logs and developers. Never branch on this text."
    )
    issues: list[ErrorIssueSchema] = Field(
        default_factory=list, description="Field-level problems. Empty unless code is validation_error."
    )
    request_id: str = Field(
        description="Correlation id for this request, also returned in the X-Request-Id response header."
    )


class ErrorResponse(Schema):
    error: ErrorBody = Field(description="The only top-level key present on any non-2xx response.")


ERROR_RESPONSES: dict[int, type[Schema]] = {
    400: ErrorResponse,
    401: ErrorResponse,
    403: ErrorResponse,
    404: ErrorResponse,
    409: ErrorResponse,
    422: ErrorResponse,
    429: ErrorResponse,
    500: ErrorResponse,
    502: ErrorResponse,
}
