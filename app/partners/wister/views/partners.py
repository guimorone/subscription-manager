from datetime import datetime
from http import HTTPStatus
from uuid import UUID

from asgiref.sync import sync_to_async
from django.http import HttpRequest
from django.utils import timezone
from ninja import Field, Router, Schema, Status

from api.schemas import ERROR_RESPONSES
from api.security import PartnerBasicAuth
from partners.models import PartnerCode, WisterPartner
from partners.webhooks import resolve_partner
from partners.wister.services.subscription_service import WisterSubscriptionService
from subscriptions.models import SubscriptionStatus, WisterSubscription
from subscriptions.schemas import PeriodData, SubscriptionData
from subscriptions.service import SubscriptionService
from users.models import User
from users.models.user_credential import PartnerUserIdCredential, UserCredentialKind
from users.service import UserService
from utils.exceptions import HTTPNotFoundException

router = Router()

wister_basic = PartnerBasicAuth(WisterPartner, PartnerCode.WISTER)


class WisterSubscribeRequest(Schema):
    wister_email: str = Field(min_length=3)
    wister_user_id: str = Field(min_length=1, description="The partner's own user identifier.")
    wister_subscription_id: str = Field(min_length=1)
    wister_password: str = Field(min_length=1)
    wister_product_type: str = Field(min_length=1)
    wister_renew_date: datetime = Field(description="When the current period ends.")
    wister_carrier_name: str = Field(min_length=1)


class WisterSubscribeResponse(Schema):
    email: str
    user_id: str
    subscription_uuid: UUID


class WisterUserInfoResponse(Schema):
    email: str
    user_id: str
    subscription_uuid: UUID
    subscription_status: str
    subscription_product_type: str


class WisterCredentialsUpdateRequest(Schema):
    email: str | None = None
    password: str | None = Field(None, min_length=1)


class WisterCredentialsUpdateResponse(Schema):
    email: str
    user_id: str


class WisterRestoreRequest(Schema):
    wister_renew_date: datetime


class WisterRestoreResponse(Schema):
    ok: bool


async def _credential(external_user_id: str) -> PartnerUserIdCredential:
    credential = (
        await PartnerUserIdCredential.objects.filter(external_user_id=external_user_id, partner__code=PartnerCode.WISTER)
        .select_related("user")
        .afirst()
    )
    if credential is None:
        raise HTTPNotFoundException()

    return credential


async def _subscription(user: User, uuid: UUID) -> WisterSubscription:
    subscription = await WisterSubscriptionService.get_user_subscription_by_uuid(user, uuid)
    if subscription is None:
        raise HTTPNotFoundException()

    return subscription


@router.post(
    "/users/subscribe",
    auth=wister_basic,
    response={HTTPStatus.CREATED: WisterSubscribeResponse, **ERROR_RESPONSES},
    summary="Create a Wister user and subscription",
    description="Idempotent on the partner's user id, so a repeated delivery returns the existing account.",
    operation_id="createWisterUserAndSubscription",
)
async def subscribe(request: HttpRequest, payload: WisterSubscribeRequest) -> Status[WisterSubscribeResponse]:
    partner = await resolve_partner(WisterPartner, PartnerCode.WISTER)

    existing = (
        await PartnerUserIdCredential.objects.filter(
            external_user_id=payload.wister_user_id, partner__code=PartnerCode.WISTER
        )
        .select_related("user")
        .afirst()
    )
    if existing is not None:
        user = existing.user
    else:
        user = await UserService.create_anonymous_user()
        await UserService.attach_email_password(user, payload.wister_email, payload.wister_password)
        await sync_to_async(PartnerUserIdCredential.objects.create)(
            user=user,
            partner=partner,
            kind=UserCredentialKind.PARTNER_USER_ID,
            external_user_id=payload.wister_user_id,
        )

    await SubscriptionService.assert_not_subscribed(user)
    await SubscriptionService.check_subscription_limits(user)

    subscription = await WisterSubscriptionService.create_subscription(
        SubscriptionData(
            user=user,
            partner=partner,
            status=SubscriptionStatus.ACTIVE,
            subscription_id=payload.wister_subscription_id,
            product_type=payload.wister_product_type,
            carrier_name=payload.wister_carrier_name,
        ),
        PeriodData(starts_at=timezone.now(), ends_at=payload.wister_renew_date),
    )

    return Status(
        HTTPStatus.CREATED,
        WisterSubscribeResponse(email=user.email, user_id=payload.wister_user_id, subscription_uuid=subscription.uuid),
    )


@router.get(
    "/users/{user_id}",
    auth=wister_basic,
    response={200: WisterUserInfoResponse, **ERROR_RESPONSES},
    summary="Read a Wister user's info",
    operation_id="getWisterUser",
)
async def get_user(request: HttpRequest, user_id: str) -> WisterUserInfoResponse:
    credential = await _credential(user_id)
    subscription = await WisterSubscription.objects.filter(user=credential.user).select_related("partner").afirst()
    if subscription is None:
        raise HTTPNotFoundException()

    return WisterUserInfoResponse(
        email=credential.user.email,
        user_id=user_id,
        subscription_uuid=subscription.uuid,
        subscription_status=str(subscription.status),
        subscription_product_type=subscription.product_type,
    )


@router.patch(
    "/users/{user_id}",
    auth=wister_basic,
    response={200: WisterCredentialsUpdateResponse, **ERROR_RESPONSES},
    summary="Update a Wister user's credentials",
    operation_id="updateWisterUserCredentials",
)
async def update_user(
    request: HttpRequest, user_id: str, payload: WisterCredentialsUpdateRequest
) -> WisterCredentialsUpdateResponse:
    credential = await _credential(user_id)
    user = credential.user

    if payload.email:
        user = await UserService.change_email(user, payload.email)
    if payload.password:
        await UserService.set_password(user, payload.password)

    return WisterCredentialsUpdateResponse(email=user.email, user_id=user_id)


@router.delete(
    "/users/{user_id}/subscriptions/{uuid:subscription_uuid}",
    auth=wister_basic,
    response={HTTPStatus.NO_CONTENT: None, **ERROR_RESPONSES},
    summary="Cancel a Wister subscription",
    operation_id="cancelWisterSubscription",
)
async def cancel(request: HttpRequest, user_id: str, subscription_uuid: UUID) -> Status[None]:
    credential = await _credential(user_id)
    subscription = await _subscription(credential.user, subscription_uuid)
    await WisterSubscriptionService.cancel_subscription_renewal(subscription)

    return Status(HTTPStatus.NO_CONTENT, None)


@router.post(
    "/users/{user_id}/subscribe/{uuid:subscription_uuid}",
    auth=wister_basic,
    response={200: WisterRestoreResponse, **ERROR_RESPONSES},
    summary="Restore a Wister subscription",
    description="Reactivates and extends the current period to the partner's renew date.",
    operation_id="restoreWisterSubscription",
)
async def restore(
    request: HttpRequest, user_id: str, subscription_uuid: UUID, payload: WisterRestoreRequest
) -> WisterRestoreResponse:
    credential = await _credential(user_id)
    subscription = await _subscription(credential.user, subscription_uuid)

    await WisterSubscriptionService.activate_subscription(subscription)
    await WisterSubscriptionService.update_most_recent_period_ends_at(subscription, payload.wister_renew_date)

    return WisterRestoreResponse(ok=True)
