from django.db import models

from partners.models.partner import PartnerCode
from partners.roku.models.config import RokuPartner
from utils.fields import EncryptedTextField
from utils.models import BaseModel


class RokuPartnerChannelApiKeys(BaseModel):
    roku_partner = models.ForeignKey(
        RokuPartner, null=True, on_delete=models.CASCADE, related_name="channels", verbose_name="Roku Partner"
    )
    channel_id = models.CharField(max_length=255, unique=True, verbose_name="Channel ID")
    api_key = EncryptedTextField(
        verbose_name="API Key", help_text="Outbound credential sent when calling the partner for this channel."
    )
    remote_config = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Remote Configuration",
        help_text="Served verbatim to the device by the channel configuration endpoint.",
    )

    class Meta:
        verbose_name = f"{PartnerCode.ROKU.label} Channel"
        verbose_name_plural = f"{PartnerCode.ROKU.label} Channels"
        db_table = "partners_roku_channels"

    def __str__(self) -> str:
        return f"API Key for {self.channel_id}"
