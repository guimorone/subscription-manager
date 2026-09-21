from collections.abc import Callable
from typing import Any

from django.contrib.admin.views.decorators import staff_member_required
from ninja import NinjaAPI

from api.errors import register_exception_handlers
from api.routers import register_routers
from utils.config import config

TAG_DESCRIPTIONS: list[dict[str, str]] = [
    {"name": "sessions", "description": "Token issue, refresh and revocation."},
    {"name": "user", "description": "The authenticated user's own account."},
    {"name": "profiles", "description": "Viewing profiles owned by the authenticated user."},
    {"name": "credentials", "description": "Alternate sign-in credentials attached to the user."},
    {"name": "subscriptions", "description": "Subscription state and entitlement."},
    {"name": "coupons", "description": "Coupon lookup and redemption."},
    {"name": "partners", "description": "Partner-authenticated operations on behalf of their users."},
    {"name": "content", "description": "Catalogue data the client renders."},
    {"name": "utils", "description": "Client bootstrap helpers."},
    {"name": "webhooks", "description": "Inbound notifications from partner platforms."},
]


def docs_decorator() -> Callable[..., Any] | None:
    """Docs and the raw schema are open locally and staff-only everywhere else."""
    return None if config.environment == "local" else staff_member_required


def build_api() -> NinjaAPI:
    instance = NinjaAPI(
        title=f"[{config.environment.upper()}] {config.api.docs.title}",
        version=config.version,
        description=config.api.docs.description,
        urls_namespace="api-v1",
        docs_decorator=docs_decorator(),
        openapi_extra={"tags": TAG_DESCRIPTIONS},
    )
    register_exception_handlers(instance)
    register_routers(instance)

    return instance


api = build_api()
