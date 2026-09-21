from uuid import UUID

from django.http import HttpRequest
from ninja import Query, Router

from api.pagination import PageQuery
from api.schemas import ERROR_RESPONSES
from api.security import jwt_bearer
from subscriptions.models import Subscription, SubscriptionPeriod
from subscriptions.schemas import (
    BillingHistoryResponse,
    BillingHistoryRow,
    CancelSubscriptionResponse,
    SubscriptionStatusApiResponse,
)
from subscriptions.service import SubscriptionService
from utils.exceptions import HTTPNotFoundException

router = Router()


async def _owned_subscription(request: HttpRequest, uuid: UUID) -> Subscription:
    """An unknown uuid and another user's uuid raise the same error, so neither can be probed."""
    subscription = await SubscriptionService.get_user_subscription_by_uuid(request.auth, uuid)
    if subscription is None:
        raise HTTPNotFoundException()

    return subscription


@router.get(
    "/status",
    auth=jwt_bearer,
    response={200: SubscriptionStatusApiResponse | None, **ERROR_RESPONSES},
    summary="Read the account's entitlement",
    description="Partner-agnostic: reports the strongest active subscription, or null when there is none.",
    operation_id="getSubscriptionStatus",
)
async def get_status(request: HttpRequest) -> SubscriptionStatusApiResponse | None:
    status = await SubscriptionService.fetch_subscription_status(request.auth)
    if status is None:
        return None

    return SubscriptionStatusApiResponse(**status.model_dump())


@router.get(
    "/{uuid:uuid}/billing-history",
    auth=jwt_bearer,
    response={200: BillingHistoryResponse, **ERROR_RESPONSES},
    summary="List the subscription's billing periods",
    description="Newest first. No total is returned, because history only ever grows.",
    operation_id="listBillingHistory",
)
async def list_billing_history(request: HttpRequest, uuid: UUID, page: Query[PageQuery]) -> BillingHistoryResponse:
    subscription = await _owned_subscription(request, uuid)
    periods = SubscriptionPeriod.objects.filter(subscription=subscription)[page.offset : page.offset + page.limit + 1]
    rows = [row async for row in periods]

    return BillingHistoryResponse(
        rows=[
            BillingHistoryRow(
                id=row.pk,
                starts_at=row.starts_at,
                ends_at=row.ends_at,
                generated_for=str(row.generated_for),
                transaction_id=row.transaction_id or None,
                amount_value=row.amount_value,
                currency_code=row.currency_code,
            )
            for row in rows[: page.limit]
        ],
        page=page.page,
        limit=page.limit,
        has_more=len(rows) > page.limit,
    )


@router.post(
    "/{uuid:uuid}/cancel",
    auth=jwt_bearer,
    response={200: CancelSubscriptionResponse, **ERROR_RESPONSES},
    summary="Cancel the subscription's renewal",
    description="Stops the next renewal. Access continues until the current period ends.",
    operation_id="cancelSubscription",
)
async def cancel_subscription(request: HttpRequest, uuid: UUID) -> CancelSubscriptionResponse:
    subscription = await _owned_subscription(request, uuid)
    await SubscriptionService.cancel_subscription_renewal(subscription)

    return CancelSubscriptionResponse(uuid=subscription.uuid, status=str(subscription.status))
