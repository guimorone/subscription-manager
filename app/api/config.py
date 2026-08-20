from django.contrib.admin.views.decorators import staff_member_required
from ninja import NinjaAPI

from utils.config import config

api = NinjaAPI(
    title=f"[{config.environment.upper()}] {config.api.docs.title}",
    version=config.version,
    description=config.api.docs.description,
    docs_decorator=staff_member_required,
)
