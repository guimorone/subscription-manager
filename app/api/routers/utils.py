from typing import Any

from django.http import HttpRequest
from ninja import Field, Router, Schema

from api.schemas import ERROR_RESPONSES
from api.security import PartnerAPIKeyAuth
from partners.models import PartnerCode
from partners.roku.models import RokuPartnerChannelApiKeys
from utils.exceptions import HTTPNotFoundException

router = Router()

roku_api_key = PartnerAPIKeyAuth([PartnerCode.ROKU])


class ViewerCountryResponse(Schema):
    country: str | None = Field(
        None, description="The country the request resolved to: the header when sent, otherwise the address guess."
    )
    viewer_country: str | None = Field(
        None, description="The X-Viewer-Country header as sent, uppercased. Null when the header was absent."
    )
    ip_country: str | None = Field(None, description="Country derived from the request address. Null when unknown.")


class RemoteConfigResponse(Schema):
    channel_id: str
    remote_config: dict[str, Any] = Field(description="Served verbatim. Contains no credentials.")


@router.get(
    "/country",
    response={200: ViewerCountryResponse, **ERROR_RESPONSES},
    summary="Echo the resolved country",
    description="Diagnostic. Each source is reported separately alongside the value the priority order picked.",
    operation_id="getViewerCountry",
)
async def get_viewer_country(request: HttpRequest) -> ViewerCountryResponse:
    return ViewerCountryResponse(
        country=getattr(request, "country", None),
        viewer_country=getattr(request, "viewer_country", None),
        ip_country=getattr(request, "ip_country", None),
    )


@router.get(
    "/config/roku/{channel_id}",
    auth=roku_api_key,
    response={200: RemoteConfigResponse, **ERROR_RESPONSES},
    summary="Read a channel's remote configuration",
    description="Authenticated with the partner-level api key. A per-channel key is an outbound credential "
    "and is never accepted here.",
    operation_id="getRokuChannelConfig",
)
async def get_roku_channel_config(request: HttpRequest, channel_id: str) -> RemoteConfigResponse:
    channel = await RokuPartnerChannelApiKeys.objects.filter(
        channel_id=channel_id, roku_partner_id=request.auth.pk
    ).afirst()
    if channel is None:
        raise HTTPNotFoundException()

    return RemoteConfigResponse(channel_id=channel.channel_id, remote_config=channel.remote_config)
