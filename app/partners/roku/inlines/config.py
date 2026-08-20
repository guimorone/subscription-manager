from partners.roku.models import RokuPartnerChannelApiKeys
from utils.inlines import BaseStackedInline


class RokuPartnerChannelApiKeysInline(BaseStackedInline):
    model = RokuPartnerChannelApiKeys
