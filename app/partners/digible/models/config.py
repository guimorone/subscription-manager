from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class DigiblePartner(Partner):
    api_base_url = models.URLField(default="http://new-integration.digible.com.br", verbose_name="API Base URL")
    endpoint = models.SlugField(max_length=100, verbose_name="Endpoint")
    endpoint_claro_co = models.SlugField(max_length=100, verbose_name="Endpoint Claro")
    endpoint_cancellation = models.SlugField(max_length=100, verbose_name="Endpoint for Cancellation")
    username = models.CharField(max_length=50, verbose_name="Username")
    password = EncryptedTextField(verbose_name="Password")
    digible_partner_id = models.PositiveIntegerField(verbose_name="Partner ID")
    partner_password = EncryptedTextField(verbose_name="Partner Password")

    class Meta:
        verbose_name = f"{PartnerCode.DIGIBLE.label} Partner"
        verbose_name_plural = f"{PartnerCode.DIGIBLE.label} Partners"

    def clean(self) -> None:
        super().clean()
        if self.endpoint:
            self.endpoint = self.endpoint.lstrip("/")
        if self.endpoint_claro_co:
            self.endpoint_claro_co = self.endpoint_claro_co.lstrip("/")
        if self.endpoint_cancellation:
            self.endpoint_cancellation = self.endpoint_cancellation.lstrip("/")
