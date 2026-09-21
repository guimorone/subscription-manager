from typing import ClassVar, Self

from django.contrib.auth import get_user_model
from django.db import models
from django.db.models import Q
from phonenumber_field.modelfields import PhoneNumberField

from partners.models import Partner, PartnerCode
from utils.models import BasePolymorphicModel
from utils.msisdn import canonical_msisdn, msisdn_lookup_candidates, pick_by_candidate_order

User = get_user_model()


class UserCredentialKind(models.TextChoices):
    PHONE_NUMBER = "phone_number", "Phone Number"
    STRIPE_CUSTOMER = "stripe_customer", "Stripe Customer"
    PARTNER_USER_ID = "partner_user_id", "Partner User ID"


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
        on_delete=models.SET_NULL,
        related_name=f"{UserCredentialKind.PHONE_NUMBER.value}_user_credentials",
        db_index=True,
        blank=True,
        null=True,
        verbose_name="Carrier Partner",
        help_text="The carrier this number was provisioned through. Leave empty when the carrier is unknown.",
        limit_choices_to={"code__in": PHONE_NUMBER_PARTNERS},
    )
    msisdn = PhoneNumberField(db_index=True, verbose_name="msisdn")
    carrier_id = models.PositiveBigIntegerField(blank=True, null=True, verbose_name="Carrier ID")
    pin_code = models.CharField(max_length=128, blank=True, verbose_name="PIN Code")

    class Meta:
        verbose_name = f"{UserCredentialKind.PHONE_NUMBER.label} User Credential"
        verbose_name_plural = f"{UserCredentialKind.PHONE_NUMBER.label} User Credentials"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["msisdn"],
                condition=~Q(msisdn=""),
                name="phone_number_user_credential_unique_msisdn",
            )
        ]

    def save(self, *args, **kwargs) -> None:
        self.kind = UserCredentialKind.PHONE_NUMBER
        super().save(*args, **kwargs)

    def clean(self) -> None:
        super().clean()
        if self.msisdn:
            canonical = canonical_msisdn(str(self.msisdn))
            self.msisdn = f"+{canonical}" if canonical.isdigit() else canonical

    @property
    def value(self) -> str:
        return str(self.msisdn) if self.msisdn else "-"

    @classmethod
    def find_by_msisdn(cls, value: str) -> Self | None:
        """Resolve a stored credential through every spelling the given number could have been written as."""
        if not (candidates := msisdn_lookup_candidates(value)):
            return None

        return pick_by_candidate_order(list(cls.objects.filter(msisdn__in=candidates)), candidates)

    @classmethod
    async def afind_by_msisdn(cls, value: str) -> Self | None:
        """Resolve a stored credential through every spelling the given number could have been written as."""
        if not (candidates := msisdn_lookup_candidates(value)):
            return None

        rows = [row async for row in cls.objects.filter(msisdn__in=candidates)]

        return pick_by_candidate_order(rows, candidates)


class StripeCustomerUserCredential(UserCredential):
    partner = models.ForeignKey(
        Partner,
        on_delete=models.SET_NULL,
        related_name=f"{UserCredentialKind.STRIPE_CUSTOMER.value}_user_credentials",
        db_index=True,
        blank=True,
        null=True,
        verbose_name="Partner",
        limit_choices_to={"code__in": [PartnerCode.STRIPE]},
    )
    customer_id = models.CharField(max_length=255, unique=True, db_index=True, verbose_name="Customer ID")

    class Meta:
        verbose_name = f"{UserCredentialKind.STRIPE_CUSTOMER.label} User Credential"
        verbose_name_plural = f"{UserCredentialKind.STRIPE_CUSTOMER.label} User Credentials"

    def save(self, *args, **kwargs) -> None:
        self.kind = UserCredentialKind.STRIPE_CUSTOMER
        super().save(*args, **kwargs)

    @property
    def value(self) -> str:
        return self.customer_id or "-"


class PartnerUserIdCredential(UserCredential):
    partner = models.ForeignKey(
        Partner,
        on_delete=models.CASCADE,
        related_name=f"{UserCredentialKind.PARTNER_USER_ID.value}_user_credentials",
        db_index=True,
        verbose_name="Partner",
    )
    external_user_id = models.CharField(max_length=255, db_index=True, verbose_name="External User ID")

    class Meta:
        verbose_name = f"{UserCredentialKind.PARTNER_USER_ID.label} User Credential"
        verbose_name_plural = f"{UserCredentialKind.PARTNER_USER_ID.label} User Credentials"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["partner", "external_user_id"], name="partner_user_id_credential_unique_per_partner"
            )
        ]

    def save(self, *args, **kwargs) -> None:
        self.kind = UserCredentialKind.PARTNER_USER_ID
        super().save(*args, **kwargs)

    @property
    def value(self) -> str:
        return self.external_user_id or "-"
