from typing import ClassVar

from django.db import models

from partners.models.partner import Partner
from utils.models import BaseModel


class WebhookEventStatus(models.TextChoices):
    SUCCEEDED = "succeeded", "Succeeded"
    FAILED = "failed", "Failed"


class WebhookEvent(BaseModel):
    partner = models.ForeignKey(
        Partner,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="webhook_events",
        db_index=True,
        verbose_name="Partner",
    )
    partner_code = models.SlugField(
        max_length=100,
        db_index=True,
        verbose_name="Partner Code",
        help_text="Recorded even when the partner cannot be resolved, so rejected deliveries stay attributable.",
    )
    status = models.CharField(max_length=20, choices=WebhookEventStatus.choices, db_index=True, verbose_name="Status")
    error_message = models.TextField(blank=True, verbose_name="Error Message")
    details = models.JSONField(default=dict, blank=True, verbose_name="Details")

    class Meta:
        verbose_name = "Webhook Event"
        verbose_name_plural = "Webhook Events"
        db_table = "partners_webhook_event"
        ordering: ClassVar[list[str]] = ["-created_at"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["partner_code", "status", "created_at"], name="webhook_event_health_idx")
        ]

    def __str__(self) -> str:
        return f"{self.partner_code} - {self.get_status_display()}"
