from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class WisterPartner(Partner):
    username = models.CharField(max_length=50, verbose_name="Username")
    password = EncryptedTextField(verbose_name="Password")

    class Meta:
        verbose_name = f"{PartnerCode.WISTER.label} Partner"
        verbose_name_plural = f"{PartnerCode.WISTER.label} Partners"
