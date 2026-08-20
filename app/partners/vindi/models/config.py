from django.db import models

from partners.models.partner import Partner, PartnerCode


class VindiPartner(Partner):
    api_base_url = models.URLField(default="https://app.vindi.com.br/api", verbose_name="API Base URL")

    class Meta:
        verbose_name = f"{PartnerCode.VINDI.label} Partner"
        verbose_name_plural = f"{PartnerCode.VINDI.label} Partners"
