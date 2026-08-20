from django.db import models

from partners.models.partner import Partner, PartnerCode


class InternalPartner(Partner):
    application_package_name = models.CharField(max_length=128, blank=True, verbose_name="Application Package Name")

    class Meta:
        verbose_name = f"{PartnerCode.INTERNAL.label} Partner"
        verbose_name_plural = f"{PartnerCode.INTERNAL.label} Partners"
