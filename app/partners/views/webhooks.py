from ninja import Router

from partners.samsung_galaxy_store.views.webhook import router as samsung_galaxy_store_router
from partners.samsung_tv.views.webhook import router as samsung_tv_router
from partners.stripe.views.webhook import router as stripe_router
from partners.vindi.views.webhook import router as vindi_router
from partners.vizio.views.webhook import router as vizio_router

router = Router()

for sub_router in (stripe_router, vizio_router, samsung_tv_router, samsung_galaxy_store_router, vindi_router):
    router.add_router("", sub_router)
