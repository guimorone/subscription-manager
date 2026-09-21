from typing import Any, Literal

from django.http import HttpRequest
from ninja import Field, Router, Schema

from api.schemas import ERROR_RESPONSES
from api.security import PartnerBasicAuth
from partners.minu.services.transaction_service import MinuTransactionService
from partners.models import MinuPartner, PartnerCode

router = Router()

minu_basic = PartnerBasicAuth(MinuPartner, PartnerCode.MINU)


class MinuCreateRequest(Schema):
    product: str = Field(min_length=1, description="Campaign name the code is minted against.")
    ref_id: str = Field(min_length=1, alias="refId", description="The partner's sale reference. Minting is idempotent.")


class MinuActivateRequest(Schema):
    code: str = Field(min_length=1)
    user_identify: str = Field(min_length=1, alias="userIdentify")


class MinuCouponResponse(Schema):
    code: str
    message: Literal["success", "failure"]
    detail: dict[str, Any] = Field(default_factory=dict)


@router.post(
    "/create",
    auth=minu_basic,
    response={200: MinuCouponResponse, **ERROR_RESPONSES},
    summary="Mint a Minu coupon code",
    operation_id="createMinuCoupon",
)
async def create(request: HttpRequest, payload: MinuCreateRequest) -> MinuCouponResponse:
    transaction = await MinuTransactionService.mint(payload.product, payload.ref_id)

    return MinuCouponResponse(
        code=transaction.coupon_code.code, message="success", detail={"refId": transaction.transaction_id}
    )


@router.post(
    "/activate",
    auth=minu_basic,
    response={200: MinuCouponResponse, **ERROR_RESPONSES},
    summary="Link a Minu coupon code to a partner identity",
    description="Idempotent for the same identity; a different identity on a linked code is refused.",
    operation_id="activateMinuCoupon",
)
async def activate(request: HttpRequest, payload: MinuActivateRequest) -> MinuCouponResponse:
    transaction = await MinuTransactionService.activate(payload.code, payload.user_identify)

    return MinuCouponResponse(
        code=transaction.coupon_code.code,
        message="success",
        detail={"userIdentify": transaction.external_identity},
    )
