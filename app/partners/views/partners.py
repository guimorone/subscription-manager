from ninja import Router

from partners.digible.views.partners import router as digible_router
from partners.minu.views.partners import router as minu_router
from partners.models import PartnerCode
from partners.playhub.views.partners import router as playhub_router
from partners.vizio.views.partners import router as vizio_router
from partners.wister.views.partners import router as wister_router

router = Router()

for code, sub_router in (
    (PartnerCode.DIGIBLE, digible_router),
    (PartnerCode.PLAYHUB, playhub_router),
    (PartnerCode.WISTER, wister_router),
    (PartnerCode.MINU, minu_router),
    (PartnerCode.VIZIO, vizio_router),
):
    router.add_router(f"/{code}", sub_router)
