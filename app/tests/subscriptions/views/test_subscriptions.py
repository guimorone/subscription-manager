from http import HTTPStatus
from typing import Any
from uuid import uuid4

import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from subscriptions.models import SubscriptionPeriod, SubscriptionStatus

pytestmark = pytest.mark.django_db(transaction=True)

BASE_URL = "/api/v1/user/subscriptions"
LOGIN_URL = "/api/v1/sessions/login"


async def _bearer(api_client: Any, user: Any) -> dict[str, str]:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_status_requires_a_bearer(api_client: Any) -> None:
    assert (await api_client.get(f"{BASE_URL}/status")).status_code == HTTPStatus.UNAUTHORIZED


async def test_status_is_null_without_a_subscription(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(f"{BASE_URL}/status", headers=headers)

    assert response.status_code == HTTPStatus.OK
    assert response.json() is None


async def test_status_reports_an_active_subscription(
    api_client: Any, user: Any, subscription_period: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(f"{BASE_URL}/status", headers=headers)

    body = response.json()
    assert body["status"] == SubscriptionStatus.ACTIVE
    assert body["has_access"] is True
    assert body["uuid"] == str(subscription_period.subscription.uuid)


async def test_billing_history_paginates_and_reports_has_more(
    api_client: Any, user: Any, subscription: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)
    now = timezone.now()
    for index in range(3):
        await SubscriptionPeriod.objects.acreate(
            subscription=subscription,
            starts_at=now - relativedelta(months=index + 1),
            ends_at=now - relativedelta(months=index),
        )

    first = await api_client.get(f"{BASE_URL}/{subscription.uuid}/billing-history", {"limit": 2}, headers=headers)

    assert first.status_code == HTTPStatus.OK
    body = first.json()
    assert len(body["rows"]) == 2
    assert body["has_more"] is True
    assert body["page"] == 1

    second = await api_client.get(
        f"{BASE_URL}/{subscription.uuid}/billing-history", {"limit": 2, "page": 2}, headers=headers
    )
    assert second.json()["has_more"] is False


async def test_an_unknown_and_a_foreign_subscription_are_indistinguishable(
    api_client: Any, user_secondary: Any, subscription: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user_secondary)

    foreign = await api_client.get(f"{BASE_URL}/{subscription.uuid}/billing-history", headers=headers)
    unknown = await api_client.get(f"{BASE_URL}/{uuid4()}/billing-history", headers=headers)

    assert foreign.status_code == unknown.status_code == HTTPStatus.NOT_FOUND
    assert foreign.json()["error"] | {"request_id": ""} == unknown.json()["error"] | {"request_id": ""}


async def test_cancelling_stops_the_renewal(
    api_client: Any, user: Any, subscription: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/{subscription.uuid}/cancel", {}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json()["status"] == SubscriptionStatus.RENEWAL_CANCELED

    await subscription.arefresh_from_db()
    assert subscription.status == SubscriptionStatus.RENEWAL_CANCELED


async def test_cancelling_a_foreign_subscription_is_a_not_found(
    api_client: Any, user_secondary: Any, subscription: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user_secondary)

    response = await api_client.post(
        f"{BASE_URL}/{subscription.uuid}/cancel", {}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
