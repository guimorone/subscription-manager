from django.db import models

from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class PlayhubPartner(Partner):
    username = models.CharField(max_length=50, verbose_name="Username")
    password = EncryptedTextField(verbose_name="Password")
    plan_duration_in_days = models.PositiveIntegerField(default=3650, verbose_name="Plan Duration in Days")

    class Meta:
        verbose_name = f"{PartnerCode.PLAYHUB.label} Partner"
        verbose_name_plural = f"{PartnerCode.PLAYHUB.label} Partners"
