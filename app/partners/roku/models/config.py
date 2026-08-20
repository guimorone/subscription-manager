from partners.models.partner import Partner, PartnerCode


class RokuPartner(Partner):
    class Meta:
        verbose_name = f"{PartnerCode.ROKU.label} Partner"
        verbose_name_plural = f"{PartnerCode.ROKU.label} Partners"
