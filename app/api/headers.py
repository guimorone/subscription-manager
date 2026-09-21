from typing import Annotated

from django.http import HttpRequest
from ninja.params.functions import Header
from pydantic import AfterValidator

from utils.exceptions import MissingViewerCountry


def _normalise_country(value: str | None) -> str | None:
    """Blank counts as absent so the address fallback applies; a malformed value is a client bug, not a fallback."""
    if value is None or not value.strip():
        return None

    country = value.strip().upper()
    if len(country) != 2 or not country.isalpha():
        raise ValueError("Must be an ISO 3166-1 alpha-2 country code.")

    return country


ViewerCountry = Annotated[
    str | None,
    AfterValidator(_normalise_country),
    Header(
        None,
        alias="X-Viewer-Country",
        description="ISO 3166-1 alpha-2 country of the viewer. Falls back to the request address when omitted.",
    ),
]


def resolve_viewer_country(request: HttpRequest, asserted: str | None) -> str:
    """The client's assertion wins and the address-derived country is the fallback. Neither present is a failure."""
    country = asserted or getattr(request, "ip_country", None) or ""
    if len(country) != 2:
        raise MissingViewerCountry()

    return country.upper()
