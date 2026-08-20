import smtplib
from typing import Any

from celery import shared_task

from utils.mail import send_email


@shared_task(
    name="utils.send_email",
    autoretry_for=(smtplib.SMTPException, ConnectionError, TimeoutError),
    retry_backoff=2,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def send_email_task(
    subject: str,
    recipients: list[str],
    template: str,
    context: dict[str, Any] | None = None,
    from_email: str | None = None,
    reply_to: list[str] | None = None,
) -> int:
    return send_email(subject, recipients, template, context, from_email, reply_to)
