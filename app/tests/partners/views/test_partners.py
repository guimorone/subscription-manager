import hashlib
import hmac
from base64 import b64encode
from http import HTTPStatus
from typing import Any

import pytest
from dateutil.relativedelta import relativedelta
from django.utils import timezone

from partners.minu.models import MinuTransaction
from subscriptions.models import SubscriptionStatus

pytestmark = pytest.mark.django_db(transaction=True)

BASE_URL = "/api/v1/partners"


def _basic(partner: Any) -> dict[str, str]:
    raw = f"{partner.username}:{partner.password}".encode()

    return {"Authorization": f"Basic {b64encode(raw).decode()}"}


async def test_the_vizio_challenge_is_signed_with_sha1(api_client: Any, partner_vizio: Any) -> None:
    response = await api_client.post(
        f"{BASE_URL}/vizio/sign-challenge",
        {"challenge": "abc"},
        content_type="application/json",
        headers={"x-api-key": partner_vizio.api_key},
    )

    expected = hmac.new(partner_vizio.app_key_secret.encode(), b"abc", hashlib.sha1).hexdigest()
    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"signed_challenge": expected}


async def test_the_vizio_challenge_needs_the_api_key(api_client: Any, partner_vizio: Any) -> None:
    response = await api_client.post(
        f"{BASE_URL}/vizio/sign-challenge", {"challenge": "abc"}, content_type="application/json"
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


async def test_a_wrong_basic_password_matches_the_no_credentials_response(api_client: Any, partner_playhub: Any) -> None:
    wrong = b64encode(f"{partner_playhub.username}:nope".encode()).decode()

    missing = await api_client.post(f"{BASE_URL}/playhub/cancel", {}, content_type="application/json")
    bad = await api_client.post(
        f"{BASE_URL}/playhub/cancel", {}, content_type="application/json", headers={"Authorization": f"Basic {wrong}"}
    )

    assert missing.status_code == bad.status_code == HTTPStatus.UNAUTHORIZED
    assert missing.json()["error"] | {"request_id": ""} == bad.json()["error"] | {"request_id": ""}


async def test_a_playhub_subscription_round_trips(
    api_client: Any, partner_playhub: Any, user: Any, patch_constance_limits: Any
) -> None:
    headers = _basic(partner_playhub)

    created = await api_client.post(
        f"{BASE_URL}/playhub/subscribe",
        {"playhub_customer_code": "cust-1", "user_id": user.pk},
        content_type="application/json",
        headers=headers,
    )
    assert created.status_code == HTTPStatus.CREATED
    assert created.json()["status"] == SubscriptionStatus.ACTIVE

    cancelled = await api_client.post(
        f"{BASE_URL}/playhub/cancel",
        {"playhub_customer_code": "cust-1"},
        content_type="application/json",
        headers=headers,
    )
    assert cancelled.json()["status"] == SubscriptionStatus.RENEWAL_CANCELED

    reactivated = await api_client.post(
        f"{BASE_URL}/playhub/reactivate",
        {"playhub_customer_code": "cust-1"},
        content_type="application/json",
        headers=headers,
    )
    assert reactivated.json()["status"] == SubscriptionStatus.ACTIVE


async def test_a_playhub_subscription_for_an_unknown_user_is_a_not_found(
    api_client: Any, partner_playhub: Any, patch_constance_limits: Any
) -> None:
    response = await api_client.post(
        f"{BASE_URL}/playhub/subscribe",
        {"playhub_customer_code": "cust-x", "user_id": 999999},
        content_type="application/json",
        headers=_basic(partner_playhub),
    )

    assert response.status_code == HTTPStatus.NOT_FOUND


async def test_a_wister_user_and_subscription_round_trip(
    api_client: Any, partner_wister: Any, patch_constance_limits: Any
) -> None:
    headers = _basic(partner_wister)
    renew_date = (timezone.now() + relativedelta(months=1)).isoformat()

    created = await api_client.post(
        f"{BASE_URL}/wister/users/subscribe",
        {
            "wister_email": "wister-user@example.com",
            "wister_user_id": "w-1",
            "wister_subscription_id": "ws-1",
            "wister_password": "secret123",
            "wister_product_type": "premium",
            "wister_renew_date": renew_date,
            "wister_carrier_name": "carrier",
        },
        content_type="application/json",
        headers=headers,
    )

    assert created.status_code == HTTPStatus.CREATED
    subscription_uuid = created.json()["subscription_uuid"]

    info = await api_client.get(f"{BASE_URL}/wister/users/w-1", headers=headers)
    assert info.json()["subscription_product_type"] == "premium"
    assert info.json()["subscription_uuid"] == subscription_uuid

    updated = await api_client.patch(
        f"{BASE_URL}/wister/users/w-1",
        {"email": "renamed@example.com"},
        content_type="application/json",
        headers=headers,
    )
    assert updated.json()["email"] == "renamed@example.com"

    cancelled = await api_client.delete(f"{BASE_URL}/wister/users/w-1/subscriptions/{subscription_uuid}", headers=headers)
    assert cancelled.status_code == HTTPStatus.NO_CONTENT

    restored = await api_client.post(
        f"{BASE_URL}/wister/users/w-1/subscribe/{subscription_uuid}",
        {"wister_renew_date": renew_date},
        content_type="application/json",
        headers=headers,
    )
    assert restored.json() == {"ok": True}


async def test_an_unknown_wister_user_is_a_not_found(api_client: Any, partner_wister: Any) -> None:
    response = await api_client.get(f"{BASE_URL}/wister/users/nope", headers=_basic(partner_wister))

    assert response.status_code == HTTPStatus.NOT_FOUND


async def test_minting_a_minu_code_is_idempotent_on_the_reference(
    api_client: Any, partner_minu: Any, coupon_campaign_minu: Any
) -> None:
    headers = _basic(partner_minu)
    body = {"product": coupon_campaign_minu.name, "refId": "sale-1"}

    first = await api_client.post(f"{BASE_URL}/minu/create", body, content_type="application/json", headers=headers)
    second = await api_client.post(f"{BASE_URL}/minu/create", body, content_type="application/json", headers=headers)

    assert first.status_code == HTTPStatus.OK
    assert first.json()["message"] == "success"
    assert first.json()["code"] == second.json()["code"]
    assert await MinuTransaction.objects.filter(transaction_id="sale-1").acount() == 1


async def test_minting_against_an_unknown_product_is_a_not_found(api_client: Any, partner_minu: Any) -> None:
    response = await api_client.post(
        f"{BASE_URL}/minu/create",
        {"product": "no-such-campaign", "refId": "sale-2"},
        content_type="application/json",
        headers=_basic(partner_minu),
    )

    assert response.status_code == HTTPStatus.NOT_FOUND


async def test_activating_a_minu_code_links_the_identity_once(
    api_client: Any, partner_minu: Any, coupon_campaign_minu: Any
) -> None:
    headers = _basic(partner_minu)
    minted = await api_client.post(
        f"{BASE_URL}/minu/create",
        {"product": coupon_campaign_minu.name, "refId": "sale-3"},
        content_type="application/json",
        headers=headers,
    )
    code = minted.json()["code"]

    activated = await api_client.post(
        f"{BASE_URL}/minu/activate",
        {"code": code, "userIdentify": "minu-user-1"},
        content_type="application/json",
        headers=headers,
    )
    assert activated.json()["detail"] == {"userIdentify": "minu-user-1"}

    again = await api_client.post(
        f"{BASE_URL}/minu/activate",
        {"code": code, "userIdentify": "minu-user-1"},
        content_type="application/json",
        headers=headers,
    )
    assert again.status_code == HTTPStatus.OK

    stolen = await api_client.post(
        f"{BASE_URL}/minu/activate",
        {"code": code, "userIdentify": "minu-user-2"},
        content_type="application/json",
        headers=headers,
    )
    assert stolen.status_code == HTTPStatus.CONFLICT


async def test_a_digible_create_returns_the_partners_own_envelope(
    api_client: Any, partner_digible: Any, patch_constance_limits: Any
) -> None:
    now = timezone.now()
    response = await api_client.get(
        f"{BASE_URL}/digible/create",
        {
            "credentialType": "MSISDN",
            "code": "sku-1",
            "uid": "u-1",
            "msisdn": "+5491112345678",
            "carrierId": 7,
            "subsDate": now.isoformat(),
            "lastBillingSuccess": now.isoformat(),
            "goodTo": (now + relativedelta(months=1)).isoformat(),
        },
        headers=_basic(partner_digible),
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["response"] is True
    assert body["subscription_status"]["platform"] == "digible"
    assert body["subscription_status"]["sku"] == "sku-1"


async def test_a_digible_failure_stays_a_two_hundred_inside_the_envelope(
    api_client: Any, partner_digible: Any, patch_constance_limits: Any
) -> None:
    response = await api_client.get(
        f"{BASE_URL}/digible/cancel",
        {
            "credentialType": "MSISDN",
            "code": "sku-1",
            "uid": "u-1",
            "msisdn": "+5491199999999",
            "date": timezone.now().isoformat(),
        },
        headers=_basic(partner_digible),
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["response"] is False
    assert body["error"] == "not_found"
    assert body["subscription_status"] is None


async def test_a_digible_auth_failure_is_the_only_non_envelope_error(api_client: Any, partner_digible: Any) -> None:
    response = await api_client.get(
        f"{BASE_URL}/digible/cancel",
        {"credentialType": "MSISDN", "code": "c", "uid": "u", "msisdn": "+5491111111111", "date": "2026-01-01T00:00:00Z"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert "error" in response.json()
