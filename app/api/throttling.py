from typing import Final

from asgiref.sync import sync_to_async
from django.core.cache import cache
from django.http import HttpRequest
from ninja.throttling import BaseThrottle

from utils.exceptions import HTTPTooManyRequestsException

KEY_TEMPLATE: Final[str] = "throttle:{scope}:{ident}"


def hit(scope: str, ident: str, limit: int, window_seconds: int) -> bool:
    """Fixed-window counter shared across workers; cache.add then cache.incr is atomic on Valkey."""
    key = KEY_TEMPLATE.format(scope=scope, ident=ident)
    cache.add(key, 0, window_seconds)
    try:
        current = cache.incr(key)
    except ValueError:
        cache.set(key, 1, window_seconds)
        current = 1

    return current <= limit


class FixedWindowThrottle(BaseThrottle):
    """Per-client request ceiling, counted in Valkey so every uvicorn worker shares it."""

    def __init__(self, scope: str, limit: int, window_seconds: int) -> None:
        self.scope = scope
        self.limit = limit
        self.window_seconds = window_seconds

    def allow_request(self, request: HttpRequest) -> bool:
        ident = self.get_ident(request)
        if not ident:
            return True

        return hit(self.scope, ident, self.limit, self.window_seconds)

    def wait(self) -> float | None:
        return float(self.window_seconds)


class LoginAttemptGuard:
    """Per-identity lockout, checked inside the operation because a throttle runs before body parsing."""

    def __init__(self, scope: str, limit: int, window_seconds: int) -> None:
        self.scope = scope
        self.limit = limit
        self.window_seconds = window_seconds

    async def check(self, identity: str) -> None:
        if not identity:
            return

        allowed = await sync_to_async(hit)(self.scope, identity.lower(), self.limit, self.window_seconds)
        if not allowed:
            raise HTTPTooManyRequestsException()


session_ip_throttle = FixedWindowThrottle("session-ip", limit=30, window_seconds=300)
login_attempt_guard = LoginAttemptGuard("login-identity", limit=10, window_seconds=900)
