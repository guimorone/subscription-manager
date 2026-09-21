from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class VindiPartner(Partner):
    api_base_url = models.URLField(default="https://app.vindi.com.br/api", verbose_name="API Base URL")
    api_token = EncryptedTextField(
        blank=True,
        verbose_name="API Token",
        help_text="Outbound credential sent when calling the partner. Not the inbound API key.",
    )

    class Meta:
        verbose_name = f"{PartnerCode.VINDI.label} Partner"
        verbose_name_plural = f"{PartnerCode.VINDI.label} Partners"
