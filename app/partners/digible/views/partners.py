from collections.abc import Coroutine
from datetime import datetime
from typing import Any, Literal

from dateutil.relativedelta import relativedelta
from django.http import HttpRequest
from ninja import Field, Query, Router, Schema

from api.schemas import ErrorResponse
from api.security import PartnerBasicAuth
from partners.digible.services.subscription_service import DigibleSubscriptionService
from partners.models import DigiblePartner, PartnerCode
from partners.webhooks import resolve_partner
from subscriptions.models import DigibleSubscription, SubscriptionStatus
from subscriptions.schemas import PeriodData, SubscriptionData
from subscriptions.service import SubscriptionService
from users.service import UserService
from utils.exceptions import APIException, HTTPBadRequestException, HTTPNotFoundException
from utils.msisdn import canonical_msisdn

router = Router()

digible_basic = PartnerBasicAuth(DigiblePartner, PartnerCode.DIGIBLE)


class DigibleBaseQuery(Schema):
    credential_type: Literal["MSISDN", "EMAIL"] = Field(alias="credentialType")
    code: str = Field(min_length=1)
    uid: str = Field(min_length=1)
    msisdn: str | None = None
    email: str | None = None


class DigibleCreateQuery(DigibleBaseQuery):
    carrier_id: int = Field(alias="carrierId")
    subs_date: datetime = Field(alias="subsDate")
    last_billing_success: datetime = Field(alias="lastBillingSuccess")
    good_to: datetime = Field(alias="goodTo")
    price: float | None = None
    password: str | None = None


class DigibleCancelQuery(DigibleBaseQuery):
    date: datetime


class DigibleRenewQuery(DigibleBaseQuery):
    good_to: datetime = Field(alias="goodTo")
    price: float | None = None


class DigibleReactivateQuery(DigibleBaseQuery):
    last_billing_success: datetime = Field(alias="lastBillingSuccess")


class DigibleSuspensionQuery(DigibleBaseQuery):
    good_to: datetime = Field(alias="goodTo")


class DigibleSubscriptionStatus(Schema):
    status: str
    created_at: datetime
    expires_at: datetime | None = None
    is_trial: bool
    platform: str
    uuid: str
    sku: str | None = None
    subscription_carrier: str | None = None


class DigibleResponse(Schema):
    response: bool = Field(description="False on every failure. The HTTP status stays 200 except for auth.")
    error: str | None = None
    detail: str | None = None
    subscription_status: DigibleSubscriptionStatus | None = None


async def _envelope(work: Coroutine[Any, Any, DigibleSubscriptionStatus | None]) -> DigibleResponse:
    """This partner reads its own envelope on failure too, so errors never reach the shared handler."""
    try:
        return DigibleResponse(response=True, subscription_status=await work)
    except APIException as error:
        return DigibleResponse(response=False, error=str(error.reason or error.code), detail=error.message)


async def _to_status(subscription: DigibleSubscription) -> DigibleSubscriptionStatus:
    period = await subscription.acurrent_period()

    return DigibleSubscriptionStatus(
        status=str(subscription.status),
        created_at=subscription.created_at,
        expires_at=period.ends_at if period else None,
        is_trial=subscription.is_trial,
        platform=str(PartnerCode.DIGIBLE),
        uuid=str(subscription.uuid),
        sku=subscription.product_id,
        subscription_carrier=subscription.phone_carrier,
    )


def _identifier(query: DigibleBaseQuery) -> str:
    """Phone identifiers keep the leading plus, because that is the spelling the credential column validates."""
    if query.credential_type == "MSISDN":
        if not query.msisdn:
            raise HTTPBadRequestException()

        canonical = canonical_msisdn(query.msisdn)

        return f"+{canonical}" if canonical.isdigit() else canonical

    if not query.email:
        raise HTTPBadRequestException()

    return query.email


async def _existing(query: DigibleBaseQuery) -> DigibleSubscription:
    identifier = _identifier(query)
    subscription = (
        await DigibleSubscription.objects.filter(phone_number__contains=identifier)
        .select_related("partner", "user")
        .afirst()
    )
    if subscription is None:
        raise HTTPNotFoundException()

    return subscription


async def _create(query: DigibleCreateQuery) -> DigibleSubscriptionStatus:
    partner = await resolve_partner(DigiblePartner, PartnerCode.DIGIBLE)
    identifier = _identifier(query)
    user = await UserService.create_phone_user(identifier, query.carrier_id, partner)

    await SubscriptionService.assert_not_subscribed(user)
    await SubscriptionService.check_subscription_limits(user)

    subscription = await DigibleSubscriptionService.create_subscription(
        SubscriptionData(
            user=user,
            partner=partner,
            status=SubscriptionStatus.ACTIVE,
            phone_carrier=str(query.carrier_id),
            phone_number=identifier,
            product_id=query.code,
        ),
        PeriodData(starts_at=query.subs_date, ends_at=query.good_to),
    )

    return await _to_status(subscription)


async def _cancel(query: DigibleCancelQuery) -> DigibleSubscriptionStatus:
    subscription = await _existing(query)
    await DigibleSubscriptionService.revoke_subscription(subscription, query.date)

    return await _to_status(subscription)


async def _suspend(query: DigibleSuspensionQuery) -> DigibleSubscriptionStatus:
    subscription = await _existing(query)
    await DigibleSubscriptionService.hold_subscription(subscription, query.good_to)

    return await _to_status(subscription)


async def _renew(query: DigibleRenewQuery) -> DigibleSubscriptionStatus:
    subscription = await _existing(query)
    await DigibleSubscriptionService.activate_subscription(subscription)
    await DigibleSubscriptionService.update_most_recent_period_ends_at(subscription, query.good_to)

    return await _to_status(subscription)


async def _reactivate(query: DigibleReactivateQuery) -> DigibleSubscriptionStatus:
    subscription = await _existing(query)
    await DigibleSubscriptionService.activate_subscription(subscription)
    await DigibleSubscriptionService.update_most_recent_period_ends_at(
        subscription, query.last_billing_success + relativedelta(months=1)
    )

    return await _to_status(subscription)


@router.get(
    "/create",
    auth=digible_basic,
    response={200: DigibleResponse, 401: ErrorResponse},
    summary="Create a Digible subscription and user",
    description="Query parameters are camelCase and the response envelope is the partner's, not ours.",
    operation_id="createDigibleSubscription",
)
async def create(request: HttpRequest, query: Query[DigibleCreateQuery]) -> DigibleResponse:
    return await _envelope(_create(query))


@router.get(
    "/cancel",
    auth=digible_basic,
    response={200: DigibleResponse, 401: ErrorResponse},
    summary="Cancel a Digible subscription",
    operation_id="cancelDigibleSubscription",
)
async def cancel(request: HttpRequest, query: Query[DigibleCancelQuery]) -> DigibleResponse:
    return await _envelope(_cancel(query))


@router.get(
    "/suspension",
    auth=digible_basic,
    response={200: DigibleResponse, 401: ErrorResponse},
    summary="Suspend a Digible subscription",
    operation_id="suspendDigibleSubscription",
)
async def suspension(request: HttpRequest, query: Query[DigibleSuspensionQuery]) -> DigibleResponse:
    return await _envelope(_suspend(query))


@router.get(
    "/renew",
    auth=digible_basic,
    response={200: DigibleResponse, 401: ErrorResponse},
    summary="Renew a Digible subscription",
    operation_id="renewDigibleSubscription",
)
async def renew(request: HttpRequest, query: Query[DigibleRenewQuery]) -> DigibleResponse:
    return await _envelope(_renew(query))


@router.get(
    "/reactivate",
    auth=digible_basic,
    response={200: DigibleResponse, 401: ErrorResponse},
    summary="Reactivate a Digible subscription",
    operation_id="reactivateDigibleSubscription",
)
async def reactivate(request: HttpRequest, query: Query[DigibleReactivateQuery]) -> DigibleResponse:
    return await _envelope(_reactivate(query))
