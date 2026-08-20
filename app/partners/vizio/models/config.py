from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class VizioPartner(Partner):
    app_key_id = EncryptedTextField(verbose_name="APP Key ID")
    app_key_secret = EncryptedTextField(verbose_name="APP Key Secret")
    signing_key = EncryptedTextField(verbose_name="Signing Key")

    class Meta:
        verbose_name = f"{PartnerCode.VIZIO.label} Partner"
        verbose_name_plural = f"{PartnerCode.VIZIO.label} Partners"
