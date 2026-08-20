from typing import ClassVar

from django.contrib.auth import get_user_model
from django.db import models
from phonenumber_field.modelfields import PhoneNumberField

from partners.models import Partner, PartnerCode
from utils.models import BasePolymorphicModel

User = get_user_model()


class UserCredentialKind(models.TextChoices):
    PHONE_NUMBER = "phone_number", "Phone Number"


class UserCredential(BasePolymorphicModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="credentials", db_index=True, verbose_name="User"
    )
    kind = models.CharField(max_length=50, choices=UserCredentialKind.choices, db_index=True, verbose_name="Kind")

    class Meta:
        verbose_name = "User Credential"
        verbose_name_plural = "User Credentials"
        db_table = "users_user_credential"
        unique_together: ClassVar[list[list[str]]] = [["user", "kind"]]

    def __str__(self) -> str:
        if hasattr(self, "partner") and self.partner:
            return f"{self.get_kind_display()} ({self.partner.name}) - {self.value}"

        return f"{self.get_kind_display()} - {self.value}"


PHONE_NUMBER_PARTNERS = [PartnerCode.DIGIBLE]


class PhoneNumberUserCredential(UserCredential):
    partner = models.ForeignKey(
        Partner,
        on_delete=models.CASCADE,
        related_name=f"{UserCredentialKind.PHONE_NUMBER.value}_user_credentials",
        db_index=True,
        verbose_name="Partner",
        limit_choices_to={"code__in": PHONE_NUMBER_PARTNERS},
    )
    msisdn = PhoneNumberField(db_index=True, verbose_name="msisdn")
    carrier_id = models.PositiveBigIntegerField(blank=True, null=True, verbose_name="Carrier ID")
    pin_code = models.CharField(max_length=128, blank=True, verbose_name="PIN Code")

    class Meta:
        verbose_name = f"{UserCredentialKind.PHONE_NUMBER.label} User Credential"
        verbose_name_plural = f"{UserCredentialKind.PHONE_NUMBER.label} User Credentials"

    def save(self, *args, **kwargs) -> None:
        self.kind = UserCredentialKind.PHONE_NUMBER
        super().save(*args, **kwargs)

    @property
    def value(self) -> str:
        return self.msisdn if self.msisdn else "-"
