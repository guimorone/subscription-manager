from http import HTTPStatus
from typing import Any
from uuid import uuid4

import pytest

pytestmark = pytest.mark.django_db(transaction=True)

BASE_URL = "/api/v1/subscriptions"
LOGIN_URL = "/api/v1/sessions/login"


async def _bearer(api_client: Any, user: Any) -> dict[str, str]:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_every_purchase_route_requires_a_bearer(api_client: Any) -> None:
    routes = [
        f"{BASE_URL}/stripe/subscribe",
        f"{BASE_URL}/apple_app_store/subscribe",
        f"{BASE_URL}/google_play_store/subscribe",
        f"{BASE_URL}/samsung_galaxy_store/subscribe",
        f"{BASE_URL}/roku/subscribe",
        f"{BASE_URL}/vindi/subscribe",
    ]

    for route in routes:
        response = await api_client.post(route, {}, content_type="application/json")
        assert response.status_code == HTTPStatus.UNAUTHORIZED, route


async def test_a_stubbed_client_returns_the_documented_bad_gateway(
    api_client: Any, user: Any, partner_stripe: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/stripe/subscribe", {"price_id": "price_1"}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.BAD_GATEWAY
    assert response.json()["error"]["code"] == "bad_gateway"
    assert response.json()["error"]["reason"] == "provider_not_implemented"


async def test_a_missing_required_field_is_rejected_before_the_client_runs(
    api_client: Any, user: Any, partner_stripe: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(f"{BASE_URL}/stripe/subscribe", {}, content_type="application/json", headers=headers)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["error"]["code"] == "validation_error"


async def test_an_unconfigured_partner_is_rejected_rather_than_reaching_a_client(
    api_client: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/vindi/subscribe", {"plan_code": "basic"}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_an_active_subscription_from_another_partner_blocks_a_purchase(
    api_client: Any, user: Any, subscription: Any, partner_stripe: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/stripe/subscribe", {"price_id": "price_1"}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["error"]["reason"] == "already_subscribed"


async def test_the_guard_runs_before_the_provider_call_on_every_partner(
    api_client: Any, user: Any, subscription: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)
    payloads = {
        f"{BASE_URL}/apple_app_store/subscribe": {"transaction_id": "tx"},
        f"{BASE_URL}/google_play_store/subscribe": {"purchase_token": "tok", "product_id": "sku"},
        f"{BASE_URL}/samsung_galaxy_store/subscribe": {"purchase_id": "pur"},
        f"{BASE_URL}/roku/subscribe": {"channel_id": "chan", "transaction_id": "tx"},
        f"{BASE_URL}/vindi/subscribe": {"plan_code": "basic"},
    }

    for route, payload in payloads.items():
        response = await api_client.post(route, payload, content_type="application/json", headers=headers)
        assert response.status_code == HTTPStatus.CONFLICT, route


async def test_an_unknown_roku_channel_is_a_not_found(
    api_client: Any, user: Any, partner_roku: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/roku/subscribe",
        {"channel_id": "nope", "transaction_id": "tx"},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.NOT_FOUND


async def test_a_cancel_route_takes_our_uuid_and_reaches_the_stub(
    api_client: Any, user: Any, partner_stripe: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/stripe/cancel",
        {"subscription_uuid": str(uuid4())},
        content_type="application/json",
        headers=headers,
    )

    assert response.status_code == HTTPStatus.BAD_GATEWAY


async def test_a_stripe_price_lookup_reaches_the_stub(
    api_client: Any, user: Any, partner_stripe: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(f"{BASE_URL}/stripe/price", {"price_id": "price_1"}, headers=headers)

    assert response.status_code == HTTPStatus.BAD_GATEWAY
