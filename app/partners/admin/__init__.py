from partners.admin import (
    partner,
    webhook_event as _webhook_event_admin,  # noqa: F401
)
from partners.apple_app_store.admin import config as _apple_app_store_admin  # noqa: F401
from partners.digible.admin import config as _digible_admin  # noqa: F401
from partners.google_play_store.admin import config as _google_play_store_admin  # noqa: F401
from partners.internal.admin import config as _internal_admin  # noqa: F401
from partners.minu.admin import config as _minu_admin  # noqa: F401
from partners.playhub.admin import config as _playhub_admin  # noqa: F401
from partners.roku.admin import config as _roku_admin  # noqa: F401
from partners.samsung_galaxy_store.admin import config as _samsung_galaxy_store_admin  # noqa: F401
from partners.samsung_tv.admin import config as _samsung_tv_admin  # noqa: F401
from partners.stripe.admin import config as _stripe_admin  # noqa: F401
from partners.vindi.admin import config as _vindi_admin  # noqa: F401
from partners.vizio.admin import config as _vizio_admin  # noqa: F401
from partners.wister.admin import config as _wister_admin  # noqa: F401

__all__ = ["partner"]
