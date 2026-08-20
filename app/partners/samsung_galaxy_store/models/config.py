from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class SamsungGalaxyStorePartner(Partner):
    api_base_url = models.URLField(default="https://api.samsungapps.com", verbose_name="API Base URL")
    service_account_id = models.UUIDField(verbose_name="Service Account ID")
    public_key = EncryptedTextField(verbose_name="Public Key")
    private_key = EncryptedTextField(verbose_name="Private Key")
    package_name = models.CharField(max_length=128, verbose_name="Package Name")

    class Meta:
        verbose_name = f"{PartnerCode.SAMSUNG_GALAXY_STORE.label} Partner"
        verbose_name_plural = f"{PartnerCode.SAMSUNG_GALAXY_STORE.label} Partners"
