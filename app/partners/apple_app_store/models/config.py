from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class AppleAppStorePartner(Partner):
    bundle_id = models.CharField(max_length=255, verbose_name="Bundle ID")
    web_bundle_id = models.CharField(max_length=255, verbose_name="Web Bundle ID")
    private_key = EncryptedTextField(verbose_name="Private Key")
    issuer_id = models.UUIDField(max_length=255, verbose_name="Issuer ID")
    key_id = models.CharField(max_length=30, verbose_name="Key ID")

    class Meta:
        verbose_name = f"{PartnerCode.APPLE_APP_STORE.label} Partner"
        verbose_name_plural = f"{PartnerCode.APPLE_APP_STORE.label} Partners"
