from http import HTTPStatus
from typing import Any

import pytest

from partners.roku.models import RokuPartnerChannelApiKeys

pytestmark = pytest.mark.django_db(transaction=True)

COUNTRY_URL = "/api/v1/utils/country"
FOREIGN_ADDRESS = "8.8.8.8"
CONFIG_URL = "/api/v1/utils/config/roku"


async def test_the_country_echo_is_open_and_reports_null_when_no_source_resolves(api_client: Any) -> None:
    response = await api_client.get(COUNTRY_URL)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"country": None, "viewer_country": None, "ip_country": None}


async def test_the_country_echo_uppercases_the_header(api_client: Any) -> None:
    response = await api_client.get(COUNTRY_URL, headers={"X-Viewer-Country": "br"})

    assert response.json()["viewer_country"] == "BR"
    assert response.json()["country"] == "BR"


async def test_the_address_is_used_when_the_header_is_absent(api_client: Any) -> None:
    response = await api_client.get(COUNTRY_URL, headers={"X-Forwarded-For": FOREIGN_ADDRESS})

    body = response.json()
    assert body["viewer_country"] is None
    assert body["ip_country"] == "US"
    assert body["country"] == "US"


async def test_a_malformed_header_binds_as_absent(api_client: Any) -> None:
    response = await api_client.get(COUNTRY_URL, headers={"X-Viewer-Country": "BRA"})

    assert response.json() == {"country": None, "viewer_country": None, "ip_country": None}


async def test_a_malformed_header_does_not_suppress_the_address(api_client: Any) -> None:
    response = await api_client.get(COUNTRY_URL, headers={"X-Viewer-Country": "BRA", "X-Forwarded-For": FOREIGN_ADDRESS})

    assert response.json()["country"] == "US"


async def test_the_header_outranks_the_address(api_client: Any) -> None:
    response = await api_client.get(COUNTRY_URL, headers={"X-Viewer-Country": "BR", "X-Forwarded-For": FOREIGN_ADDRESS})

    body = response.json()
    assert body["country"] == "BR"
    assert body["ip_country"] == "US"


async def test_the_channel_config_requires_the_partner_api_key(api_client: Any, partner_roku: Any) -> None:
    channel = await RokuPartnerChannelApiKeys.objects.acreate(
        roku_partner=partner_roku, channel_id="chan-1", api_key="outbound-key", remote_config={"ads": False}
    )

    assert (await api_client.get(f"{CONFIG_URL}/{channel.channel_id}")).status_code == HTTPStatus.UNAUTHORIZED


async def test_a_per_channel_key_is_rejected_like_no_key_at_all(api_client: Any, partner_roku: Any) -> None:
    channel = await RokuPartnerChannelApiKeys.objects.acreate(
        roku_partner=partner_roku, channel_id="chan-2", api_key="outbound-key", remote_config={"ads": False}
    )

    missing = await api_client.get(f"{CONFIG_URL}/{channel.channel_id}")
    channel_key = await api_client.get(f"{CONFIG_URL}/{channel.channel_id}", headers={"x-api-key": channel.api_key})

    assert missing.status_code == channel_key.status_code == HTTPStatus.UNAUTHORIZED


async def test_the_partner_api_key_serves_the_remote_config(api_client: Any, partner_roku: Any) -> None:
    channel = await RokuPartnerChannelApiKeys.objects.acreate(
        roku_partner=partner_roku, channel_id="chan-3", api_key="outbound-key", remote_config={"ads": False}
    )

    response = await api_client.get(f"{CONFIG_URL}/{channel.channel_id}", headers={"x-api-key": partner_roku.api_key})

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"channel_id": "chan-3", "remote_config": {"ads": False}}


async def test_another_partners_api_key_is_rejected(api_client: Any, partner_roku: Any, partner_internal: Any) -> None:
    channel = await RokuPartnerChannelApiKeys.objects.acreate(
        roku_partner=partner_roku, channel_id="chan-4", api_key="outbound-key", remote_config={}
    )

    response = await api_client.get(f"{CONFIG_URL}/{channel.channel_id}", headers={"x-api-key": partner_internal.api_key})

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_an_unknown_channel_is_a_not_found(api_client: Any, partner_roku: Any) -> None:
    response = await api_client.get(f"{CONFIG_URL}/nope", headers={"x-api-key": partner_roku.api_key})

    assert response.status_code == HTTPStatus.NOT_FOUND
