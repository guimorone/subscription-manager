from users.models.user_agreement import UserAgreement
from utils.inlines import BaseStackedInline


class UserAgreementInline(BaseStackedInline):
    model = UserAgreement
    fields = ("kind", "version", "agreed_at")
