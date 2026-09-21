from collections.abc import Awaitable, Callable
from inspect import iscoroutinefunction, markcoroutinefunction
from typing import Final, cast

import iptocc
import structlog
from django.conf import settings
from django.http import HttpRequest, HttpResponse

REQUEST_ID_HEADER: Final[str] = "X-Request-Id"
VIEWER_COUNTRY_HEADER: Final[str] = "X-Viewer-Country"
FORWARDED_FOR_HEADER: Final[str] = "X-Forwarded-For"

GetResponse = Callable[[HttpRequest], HttpResponse | Awaitable[HttpResponse]]

logger = structlog.get_logger(__name__)


class BaseMiddleware:
    """Sync and async capable middleware base. Subclasses override before and after."""

    sync_capable = True
    async_capable = True

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response
        if iscoroutinefunction(get_response):
            markcoroutinefunction(self)

    def __call__(self, request: HttpRequest) -> HttpResponse | Awaitable[HttpResponse]:
        if iscoroutinefunction(self):
            return self.__acall__(request)

        self.before(request)

        return self.after(request, cast(HttpResponse, self.get_response(request)))

    async def __acall__(self, request: HttpRequest) -> HttpResponse:
        self.before(request)

        return self.after(request, await cast(Awaitable[HttpResponse], self.get_response(request)))

    def before(self, request: HttpRequest) -> None:
        return None

    def after(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        return response


class RequestIdMiddleware(BaseMiddleware):
    """Echoes the bound request id back to the caller so it can be quoted in a bug report."""

    def before(self, request: HttpRequest) -> None:
        request.request_id = str(structlog.contextvars.get_contextvars().get("request_id", ""))

    def after(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        if request_id := getattr(request, "request_id", ""):
            response.headers.setdefault(REQUEST_ID_HEADER, request_id)

        return response


def client_ip(request: HttpRequest, num_proxies: int | None) -> str:
    """The caller's address, trusting only as many X-Forwarded-For hops as the deployment declares."""
    remote_addr = request.META.get("REMOTE_ADDR", "")
    if not num_proxies:
        return remote_addr

    forwarded = request.headers.get(FORWARDED_FOR_HEADER, "")
    if not forwarded:
        return remote_addr

    hops = [part.strip() for part in forwarded.split(",") if part.strip()]
    if len(hops) < num_proxies:
        return remote_addr

    return hops[-num_proxies]


class ViewerCountryMiddleware(BaseMiddleware):
    """Resolves the viewer country as header first, address second, and logs every source alongside the result."""

    def before(self, request: HttpRequest) -> None:
        request.viewer_country = self.asserted_country(request.headers.get(VIEWER_COUNTRY_HEADER))

        address = client_ip(request, getattr(settings, "NINJA_NUM_PROXIES", None))
        request.client_ip = address
        request.ip_country = self.resolve_country(address)

        request.country = request.viewer_country or request.ip_country

        bound = {"client_ip": address, "ip_country": request.ip_country, "country": request.country}
        if request.viewer_country:
            bound["viewer_country"] = request.viewer_country

        structlog.contextvars.bind_contextvars(**bound)

    def asserted_country(self, raw: str | None) -> str | None:
        """A malformed header binds as absent, so neither the logs nor the echo can report a non-code."""
        country = (raw or "").strip().upper()

        return country if len(country) == 2 and country.isalpha() else None

    def resolve_country(self, address: str) -> str | None:
        if not address:
            return None

        try:
            return iptocc.country_code(address)
        except Exception:
            logger.warning("ip_country_lookup_failed")

            return None
