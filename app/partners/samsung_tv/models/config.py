from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class SamsungTvPartner(Partner):
    app_security_key = EncryptedTextField(verbose_name="App Security Key")

    class Meta:
        verbose_name = f"{PartnerCode.SAMSUNG_TV.label} Partner"
        verbose_name_plural = f"{PartnerCode.SAMSUNG_TV.label} Partners"
