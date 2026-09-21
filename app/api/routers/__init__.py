from ninja import NinjaAPI

from api.routers.content import router as content_router
from api.routers.utils import router as utils_router
from api.throttling import session_ip_throttle
from authentication.views.sessions import router as sessions_router
from coupons.views.coupons import router as coupons_router
from partners.views.partners import router as partners_router
from partners.views.webhooks import router as webhooks_router
from profiles.views.profiles import router as profiles_router
from subscriptions.views.purchases import router as purchases_router
from subscriptions.views.subscriptions import router as user_subscriptions_router
from users.views.user import router as user_router

__all__ = ["register_routers"]


def register_routers(api: NinjaAPI) -> None:
    """Mount every v1 router. Nested prefixes are registered before their parent so they are not shadowed."""
    api.add_router("/sessions", sessions_router, tags=["sessions"], throttle=[session_ip_throttle])
    api.add_router("/user/profiles", profiles_router, tags=["profiles"])
    api.add_router("/user/subscriptions", user_subscriptions_router, tags=["subscriptions"])
    api.add_router("/user", user_router, tags=["user"])
    api.add_router("/subscriptions", purchases_router, tags=["purchases"])
    api.add_router("/coupons", coupons_router, tags=["coupons"])
    api.add_router("/content", content_router, tags=["content"])
    api.add_router("/utils", utils_router, tags=["utils"])
    api.add_router("/webhooks", webhooks_router, tags=["webhooks"])
    api.add_router("/partners", partners_router, tags=["partners"])
