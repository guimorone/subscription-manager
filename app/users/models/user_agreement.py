from typing import ClassVar

from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

from utils.models import BaseModel

User = get_user_model()


class UserAgreementKind(models.TextChoices):
    TERMS_OF_USE = "terms_of_use", "Terms of Use"
    PRIVACY_POLICY = "privacy_policy", "Privacy Policy"


class UserAgreement(BaseModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="agreements", db_index=True, verbose_name="User"
    )
    kind = models.CharField(max_length=50, choices=UserAgreementKind.choices, db_index=True, verbose_name="Kind")
    version = models.CharField(max_length=50, db_index=True, verbose_name="Version")
    agreed_at = models.DateTimeField(default=timezone.now, verbose_name="Agreed At")

    class Meta:
        verbose_name = "User Agreement"
        verbose_name_plural = "User Agreements"
        db_table = "users_user_agreement"
        unique_together: ClassVar[list[list[str]]] = [["user", "kind", "version"]]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} v{self.version} - {self.user}"
