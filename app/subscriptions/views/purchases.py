from ninja import Router

from partners.apple_app_store.views.purchase import router as apple_app_store_router
from partners.google_play_store.views.purchase import router as google_play_store_router
from partners.models import PartnerCode
from partners.roku.views.purchase import router as roku_router
from partners.samsung_galaxy_store.views.purchase import router as samsung_galaxy_store_router
from partners.stripe.views.purchase import router as stripe_router
from partners.vindi.views.purchase import router as vindi_router

router = Router()

for code, sub_router in (
    (PartnerCode.STRIPE, stripe_router),
    (PartnerCode.APPLE_APP_STORE, apple_app_store_router),
    (PartnerCode.GOOGLE_PLAY_STORE, google_play_store_router),
    (PartnerCode.SAMSUNG_GALAXY_STORE, samsung_galaxy_store_router),
    (PartnerCode.ROKU, roku_router),
    (PartnerCode.VINDI, vindi_router),
):
    router.add_router(f"/{code}", sub_router)
