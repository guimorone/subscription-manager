import secrets

from dateutil.relativedelta import relativedelta
from django.utils import timezone

from coupons.models import CouponCode
from coupons.models.coupon_campaing import MinuCouponCampaing
from partners.minu.models import MinuTransaction
from utils.exceptions import HTTPConflictException, HTTPNotFoundException

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 12


def generate_coupon_code() -> str:
    """Ambiguous characters are excluded because these codes are read off a printed giftcard."""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


class MinuTransactionService:
    @staticmethod
    async def mint(product: str, reference_id: str) -> MinuTransaction:
        """One code per reference id, so a retried giftcard sale cannot mint a second code."""
        if existing := await MinuTransactionService.get_by_reference(reference_id):
            return existing

        campaing = await MinuCouponCampaing.objects.filter(name=product).select_related("partner").afirst()
        if campaing is None:
            raise HTTPNotFoundException()

        starts_at = timezone.now()
        coupon_code = await CouponCode.objects.acreate(
            code=generate_coupon_code(),
            campaing=campaing,
            max_redemptions=1,
            start_date=starts_at,
            expiration_date=starts_at + relativedelta(days=campaing.duration_in_days),
        )

        return await MinuTransaction.objects.acreate(transaction_id=reference_id, coupon_code=coupon_code)

    @staticmethod
    async def get_by_reference(reference_id: str) -> MinuTransaction | None:
        return await MinuTransaction.objects.filter(transaction_id=reference_id).select_related("coupon_code").afirst()

    @staticmethod
    async def activate(code: str, external_identity: str) -> MinuTransaction:
        """Links the code to a partner identity once. A second identity on the same code is refused."""
        transaction = await MinuTransaction.objects.filter(coupon_code__code=code).select_related("coupon_code").afirst()
        if transaction is None:
            raise HTTPNotFoundException()

        if transaction.external_identity and transaction.external_identity != external_identity:
            raise HTTPConflictException()

        transaction.external_identity = external_identity
        transaction.linked_at = transaction.linked_at or timezone.now()
        await transaction.asave(update_fields=["external_identity", "linked_at", "updated_at"])

        return transaction
