from http import HTTPStatus

from dateutil.relativedelta import relativedelta
from django.http import HttpRequest
from django.utils import timezone
from ninja import Field, Router, Schema, Status

from api.schemas import ERROR_RESPONSES
from api.security import PartnerBasicAuth
from partners.models import PartnerCode, PlayhubPartner
from partners.playhub.services.subscription_service import PlayhubSubscriptionService
from partners.webhooks import resolve_partner
from subscriptions.models import PlayhubSubscription, SubscriptionStatus
from subscriptions.schemas import PeriodData, SubscriptionData, SubscriptionStatusApiResponse
from subscriptions.service import SubscriptionService
from users.service import UserService
from utils.exceptions import HTTPNotFoundException

router = Router()

playhub_basic = PartnerBasicAuth(PlayhubPartner, PartnerCode.PLAYHUB)


class PlayhubSubscribeRequest(Schema):
    playhub_customer_code: str = Field(min_length=1, description="The partner's own customer identifier.")
    user_id: int = Field(description="Our user id, as returned when the account was created.")
    product_id: str = Field("", description="Defaults to the customer code when the partner sends no product.")


class PlayhubCustomerRequest(Schema):
    playhub_customer_code: str = Field(min_length=1)


async def _status(subscription: PlayhubSubscription) -> SubscriptionStatusApiResponse:
    """Callers pass a subscription whose user is already loaded, since the attribute access is synchronous."""
    status = await PlayhubSubscriptionService.fetch_subscription_status(subscription.user)
    if status is None:
        raise HTTPNotFoundException()

    return SubscriptionStatusApiResponse(**status.model_dump())


async def _by_customer_code(customer_code: str) -> PlayhubSubscription:
    subscription = (
        await PlayhubSubscription.objects.filter(customer_code=customer_code).select_related("partner", "user").afirst()
    )
    if subscription is None:
        raise HTTPNotFoundException()

    return subscription


@router.post(
    "/subscribe",
    auth=playhub_basic,
    response={HTTPStatus.CREATED: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Create a Playhub subscription",
    description="The period length comes from the partner's plan duration, which is admin-editable.",
    operation_id="createPlayhubSubscription",
)
async def subscribe(request: HttpRequest, payload: PlayhubSubscribeRequest) -> Status[SubscriptionStatusApiResponse]:
    user = await UserService.get_user_by_id(payload.user_id)
    if user is None:
        raise HTTPNotFoundException()

    await SubscriptionService.assert_not_subscribed(user)
    await SubscriptionService.check_subscription_limits(user)

    partner = await resolve_partner(PlayhubPartner, PartnerCode.PLAYHUB)
    starts_at = timezone.now()
    subscription = await PlayhubSubscriptionService.create_subscription(
        SubscriptionData(
            user=user,
            partner=partner,
            status=SubscriptionStatus.ACTIVE,
            customer_code=payload.playhub_customer_code,
            product_id=payload.product_id or payload.playhub_customer_code,
        ),
        PeriodData(starts_at=starts_at, ends_at=starts_at + relativedelta(days=partner.plan_duration_in_days)),
    )

    return Status(HTTPStatus.CREATED, await _status(subscription))


@router.post(
    "/cancel",
    auth=playhub_basic,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Cancel a Playhub subscription",
    operation_id="cancelPlayhubSubscription",
)
async def cancel(request: HttpRequest, payload: PlayhubCustomerRequest) -> SubscriptionStatusApiResponse:
    subscription = await _by_customer_code(payload.playhub_customer_code)
    await PlayhubSubscriptionService.cancel_subscription_renewal(subscription)

    return await _status(subscription)


@router.post(
    "/reactivate",
    auth=playhub_basic,
    response={200: SubscriptionStatusApiResponse, **ERROR_RESPONSES},
    summary="Reactivate a Playhub subscription",
    operation_id="reactivatePlayhubSubscription",
)
async def reactivate(request: HttpRequest, payload: PlayhubCustomerRequest) -> SubscriptionStatusApiResponse:
    subscription = await _by_customer_code(payload.playhub_customer_code)
    await PlayhubSubscriptionService.activate_subscription(subscription)

    return await _status(subscription)
