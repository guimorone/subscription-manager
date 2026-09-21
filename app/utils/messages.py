from typing import Final

UNEXPECTED_ERROR: Final[str] = "An error occurred"
INTERNAL_ERROR: Final[str] = "An unexpected error occurred"
BAD_REQUEST: Final[str] = "Bad request"
UNAUTHORIZED: Final[str] = "Unauthorized"
FORBIDDEN: Final[str] = "Forbidden"
NOT_FOUND: Final[str] = "Not found"
CONFLICT: Final[str] = "Resource already exists"
VALIDATION_FAILED: Final[str] = "Request validation failed"
RATE_LIMITED: Final[str] = "Too many requests"

INVALID_CREDENTIALS: Final[str] = "Invalid credentials"
SOCIAL_PROVIDER_NOT_CONFIGURED: Final[str] = "The requested social provider is not configured"
SOCIAL_TOKEN_INVALID: Final[str] = "The social identity token could not be verified"
JWT_TOKEN_EXPIRED: Final[str] = "JWT token has expired"
JWT_TOKEN_INVALID: Final[str] = "JWT token is not valid"
USER_NOT_ACTIVE: Final[str] = "User is not active"

ACTIVE_SUBSCRIPTIONS_LIMIT_REACHED: Final[str] = "Active subscriptions limit reached"
ACTIVE_SESSIONS_LIMIT_REACHED: Final[str] = "Active sessions limit reached"

MALFORMED_LANGUAGE_HEADER: Final[str] = "The X-Language header is not a well-formed language tag"
MISSING_VIEWER_COUNTRY: Final[str] = (
    "A viewer country is required and could not be resolved from the header or the request address"
)
ALREADY_SUBSCRIBED: Final[str] = "This account already has an active subscription"
PROVIDER_NOT_IMPLEMENTED: Final[str] = "This provider integration is not available yet"

CHARACTER_NOT_FOUND: Final[str] = "Character not found"
COUPON_REGION_MISMATCH: Final[str] = "This coupon is not available in your region"
USER_ALREADY_EXISTS: Final[str] = "User already exists"
IDENTITY_CODE_ALREADY_EXISTS: Final[str] = "Identity code already exists"
