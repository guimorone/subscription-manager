from typing import ClassVar

from django.db import models

from partners.google_play_store.models.config import GooglePlayStorePartner
from partners.models.partner import PartnerCode
from utils.models import BaseModel

DEFAULT_GOOGLE_PLAY_STORE_SCOPE = "https://www.googleapis.com/auth/androidpublisher"


class GooglePlayStoreScopes(BaseModel):
    google_play_store_partner = models.ForeignKey(
        GooglePlayStorePartner,
        null=True,
        on_delete=models.CASCADE,
        related_name="scopes",
        verbose_name="Google Play Store Partner",
    )
    scope = models.URLField(default=DEFAULT_GOOGLE_PLAY_STORE_SCOPE, verbose_name="Scope")

    class Meta:
        verbose_name = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Scope"
        verbose_name_plural = f"{PartnerCode.GOOGLE_PLAY_STORE.label} Scopes"
        db_table = "partners_google_play_store_scope"
        unique_together: ClassVar[list[list[str]]] = [["google_play_store_partner", "scope"]]

    def save(self, *args, **kwargs) -> None:
        if not self.scope:
            self.scope = DEFAULT_GOOGLE_PLAY_STORE_SCOPE
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Scope {self.scope}"
