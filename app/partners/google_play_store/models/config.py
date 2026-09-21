from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedJSONField


class GooglePlayStorePartner(Partner):
    credentials = EncryptedJSONField(verbose_name="Credentials")
    application_package_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Application Package Name",
        help_text="Notifications are routed to this partner by matching the package name in the payload.",
    )

    class Meta:
        verbose_name = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Partner"
        verbose_name_plural = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Partners"
