from partners.models.partner import Partner, PartnerCode
from utils.fields import EncryptedJSONField


class GooglePlayStorePartner(Partner):
    credentials = EncryptedJSONField(verbose_name="Credentials")

    class Meta:
        verbose_name = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Partner"
        verbose_name_plural = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Partners"
