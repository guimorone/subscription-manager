from http import HTTPStatus
from typing import Any

import pytest

pytestmark = pytest.mark.django_db(transaction=True)

BASE_URL = "/api/v1/coupons"
LOGIN_URL = "/api/v1/sessions/login"
BRAZIL = {"X-Viewer-Country": "BR"}
ARGENTINA = {"X-Viewer-Country": "AR"}
FOREIGN_ADDRESS = "8.8.8.8"


async def _bearer(api_client: Any, user: Any) -> dict[str, str]:
    login = await api_client.post(
        LOGIN_URL, {"email": user.email, "password": "testpass123"}, content_type="application/json"
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_looking_up_a_coupon_needs_no_country(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(f"{BASE_URL}/by-code/{coupon_code.code}", headers=headers)

    assert response.status_code == HTTPStatus.OK
    assert response.json()["code"] == coupon_code.code
    assert response.json()["can_redeem"] is True


async def test_an_unknown_code_is_a_not_found(api_client: Any, user: Any, patch_constance_limits: Any) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.get(f"{BASE_URL}/by-code/NOPE", headers=headers)

    assert response.status_code == HTTPStatus.NOT_FOUND


async def test_check_without_a_header_or_a_locatable_address_is_rejected(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/check", {"code": coupon_code.code}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json()["error"]["reason"] == "missing_viewer_country"


async def test_redeem_without_a_header_or_a_locatable_address_is_rejected(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/redeem", {"code": coupon_code.code}, content_type="application/json", headers=headers
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json()["error"]["reason"] == "missing_viewer_country"


async def test_a_malformed_header_is_a_validation_error_not_a_fallback(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/check",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, "X-Viewer-Country": "BRA"},
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["error"]["code"] == "validation_error"


async def test_the_address_fallback_feeds_the_region_gate(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/check",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, "X-Forwarded-For": FOREIGN_ADDRESS},
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json()["error"]["reason"] == "coupon_region_mismatch"


async def test_the_header_wins_over_the_address(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/check",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, **BRAZIL, "X-Forwarded-For": FOREIGN_ADDRESS},
    )

    assert response.status_code == HTTPStatus.OK


async def test_an_out_of_region_country_is_rejected_by_both_check_and_redeem(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    checked = await api_client.post(
        f"{BASE_URL}/check",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, **ARGENTINA},
    )
    redeemed = await api_client.post(
        f"{BASE_URL}/redeem",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, **ARGENTINA},
    )

    assert checked.status_code == redeemed.status_code == HTTPStatus.BAD_REQUEST
    assert checked.json()["error"]["reason"] == redeemed.json()["error"]["reason"] == "coupon_region_mismatch"


async def test_an_in_region_country_passes_check_and_redeems(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    checked = await api_client.post(
        f"{BASE_URL}/check", {"code": coupon_code.code}, content_type="application/json", headers={**headers, **BRAZIL}
    )
    assert checked.status_code == HTTPStatus.OK

    redeemed = await api_client.post(
        f"{BASE_URL}/redeem",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, **BRAZIL},
    )

    assert redeemed.status_code == HTTPStatus.OK
    body = redeemed.json()
    assert body["code"] == coupon_code.code
    assert body["subscription_uuid"]

    await coupon_code.arefresh_from_db()
    assert coupon_code.current_redemptions == 1


async def test_an_expired_coupon_is_rejected(
    api_client: Any, user: Any, coupon_code_expired: Any, patch_constance_limits: Any
) -> None:
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/check",
        {"code": coupon_code_expired.code},
        content_type="application/json",
        headers={**headers, **BRAZIL},
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST


async def test_a_region_agnostic_campaign_accepts_any_country(
    api_client: Any, user: Any, coupon_code: Any, patch_constance_limits: Any
) -> None:
    campaign = coupon_code.campaing
    campaign.region = None
    await campaign.asave()

    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/check",
        {"code": coupon_code.code},
        content_type="application/json",
        headers={**headers, **ARGENTINA},
    )

    assert response.status_code == HTTPStatus.OK


async def test_redeeming_a_stripe_code_through_the_internal_route_is_rejected(
    api_client: Any, user: Any, coupon_campaign_stripe: Any, patch_constance_limits: Any
) -> None:
    from dateutil.relativedelta import relativedelta
    from django.utils import timezone

    from coupons.models import CouponCode

    now = timezone.now()
    code = await CouponCode.objects.acreate(
        code="STRIPE-ONLY",
        campaing=coupon_campaign_stripe,
        current_redemptions=0,
        max_redemptions=5,
        start_date=now - relativedelta(days=1),
        expiration_date=now + relativedelta(days=5),
    )
    headers = await _bearer(api_client, user)

    response = await api_client.post(
        f"{BASE_URL}/redeem", {"code": code.code}, content_type="application/json", headers={**headers, **BRAZIL}
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
