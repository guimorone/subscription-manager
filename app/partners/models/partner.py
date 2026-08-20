from typing import ClassVar

from django.db import models

from utils.auth import generate_api_key
from utils.choices import PARTNER_CODE_LABELS
from utils.fields import EncryptedTextField
from utils.models import BasePolymorphicModel


# NOTE: keyed by slug, never by position, so PARTNER_CODE_CHOICES can be reordered safely
class PartnerCode(models.TextChoices):
    INTERNAL = "internal", PARTNER_CODE_LABELS["internal"]
    APPLE_APP_STORE = "apple_app_store", PARTNER_CODE_LABELS["apple_app_store"]
    DIGIBLE = "digible", PARTNER_CODE_LABELS["digible"]
    GOOGLE_PLAY_STORE = "google_play_store", PARTNER_CODE_LABELS["google_play_store"]
    MINU = "minu", PARTNER_CODE_LABELS["minu"]
    PLAYHUB = "playhub", PARTNER_CODE_LABELS["playhub"]
    ROKU = "roku", PARTNER_CODE_LABELS["roku"]
    SAMSUNG_GALAXY_STORE = "samsung_galaxy_store", PARTNER_CODE_LABELS["samsung_galaxy_store"]
    SAMSUNG_TV = "samsung_tv", PARTNER_CODE_LABELS["samsung_tv"]
    STRIPE = "stripe", PARTNER_CODE_LABELS["stripe"]
    VINDI = "vindi", PARTNER_CODE_LABELS["vindi"]
    VIZIO = "vizio", PARTNER_CODE_LABELS["vizio"]
    WISTER = "wister", PARTNER_CODE_LABELS["wister"]


class Partner(BasePolymorphicModel):
    code = models.SlugField(
        max_length=100, unique=True, choices=PartnerCode.choices, default=PartnerCode.INTERNAL, verbose_name="Code"
    )
    description = models.TextField(blank=True, verbose_name="Description")
    api_key = EncryptedTextField(default=generate_api_key, verbose_name="API Key")
    is_active = models.BooleanField(default=True, verbose_name="Is Active")

    class Meta:
        verbose_name = "Partner"
        verbose_name_plural = "Partners"
        db_table = "partners_partner"
        ordering: ClassVar[list[str]] = ["code"]

    @property
    def name(self) -> str:
        return str(PartnerCode(self.code).label)

    @property
    def kind(self) -> str:
        return self.code

    def regenerate_api_key(self) -> str:
        self.api_key = generate_api_key()
        return self.api_key

    def save(self, *args, **kwargs) -> None:
        if self.code:
            self.code = self.code.lower()
        if not self.api_key:
            self.regenerate_api_key()

        super().save(*args, **kwargs)

    def clean(self) -> None:
        super().clean()
        for field in self._meta.fields:
            if isinstance(field, models.URLField):
                value = getattr(self, field.name)
                if value and isinstance(value, str):
                    setattr(self, field.name, value.rstrip("/"))

    def __str__(self) -> str:
        return f"{self.name}"
