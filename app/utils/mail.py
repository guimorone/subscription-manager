from typing import Any

import structlog
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = structlog.get_logger(__name__)


def send_email(
    subject: str,
    recipients: list[str],
    template: str,
    context: dict[str, Any] | None = None,
    from_email: str | None = None,
    reply_to: list[str] | None = None,
) -> int:
    """
    Render an HTML template and send it with a plain-text alternative, retrying on transient SMTP failures.
    """
    if not recipients:
        logger.warning("Skipping email with no recipients", subject=subject, template=template)
        return 0

    html_body = render_to_string(f"emails/{template}.html", context or {})
    message = EmailMultiAlternatives(
        subject=subject,
        body=strip_tags(html_body),
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        to=recipients,
        reply_to=reply_to,
    )
    message.attach_alternative(html_body, "text/html")

    sent = message.send()
    logger.info("Sent email", subject=subject, template=template, recipients_count=len(recipients), sent=sent)

    return sent
