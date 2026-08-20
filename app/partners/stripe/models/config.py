from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedTextField


class StripePartner(Partner):
    secret_key = EncryptedTextField(verbose_name="Secret Key")
    webhook_secret = EncryptedTextField(verbose_name="Webhook Secret")

    class Meta:
        verbose_name = f"{PartnerCode.STRIPE.label} Partner"
        verbose_name_plural = f"{PartnerCode.STRIPE.label} Partners"
