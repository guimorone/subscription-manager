from utils import messages
from utils.exceptions import ErrorReason, HTTPBadRequestException, HTTPNotFoundException


class CouponNotFoundError(HTTPNotFoundException):
    message = "Coupon not found"


class CouponCannotBeRedeemedError(HTTPBadRequestException):
    message = "Coupon cannot be redeemed"


class CouponNotInternalCampaignError(HTTPBadRequestException):
    message = "Coupon is not an internal campaign"


class CouponNotMinuCampaignError(HTTPBadRequestException):
    message = "Coupon is not a Minu campaign"


class CouponNotStripeCampaignError(HTTPBadRequestException):
    message = "Coupon is not a Stripe campaign"


class MinuCouponRequiresParamsError(HTTPBadRequestException):
    message = "Minu coupon redemption requires minu_user_identity and minu_product_id"


class StripeCouponRequiresParamsError(HTTPBadRequestException):
    message = "Stripe coupon redemption requires stripe_subscription_id and stripe_subscription_status"


class StripeCouponCampaignMissingPriceIdError(HTTPBadRequestException):
    message = "Stripe coupon campaign missing price_id"


class CouponRegionMismatchError(HTTPBadRequestException):
    message = messages.COUPON_REGION_MISMATCH
    reason = ErrorReason.COUPON_REGION_MISMATCH
