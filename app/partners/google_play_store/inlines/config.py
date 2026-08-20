from partners.google_play_store.models import GooglePlayStoreScopes
from utils.inlines import BaseStackedInline


class GooglePlayStoreScopesInline(BaseStackedInline):
    model = GooglePlayStoreScopes
