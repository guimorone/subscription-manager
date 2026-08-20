from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class MinuPartner(Partner):
    event_uri = models.URLField(verbose_name="Event URI")
    username = models.CharField(max_length=50, verbose_name="Username")
    password = EncryptedTextField(verbose_name="Password")
    authorization_token = EncryptedTextField(verbose_name="Authorization Token")

    class Meta:
        verbose_name = f"{PartnerCode.MINU.label} Partner"
        verbose_name_plural = f"{PartnerCode.MINU.label} Partners"
