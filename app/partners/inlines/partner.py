from partners.models import Partner
from utils.inlines import BaseStackedInline


class PartnerInline(BaseStackedInline):
    model = Partner
    fields = ("code", "description", "is_active")
