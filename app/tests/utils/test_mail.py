from typing import Any
from unittest.mock import patch

import pytest
from django.core import mail

from utils.mail import send_email
from utils.tasks import send_email_task


@pytest.fixture(autouse=True)
def _locmem_email(settings: Any) -> None:
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"


def test_send_email_delivers_html_and_plain_text() -> None:
    mail.outbox.clear()

    sent = send_email(subject="Welcome", recipients=["someone@example.com"], template="base")

    assert sent == 1
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.subject == "Welcome"
    assert message.to == ["someone@example.com"]
    assert message.alternatives[0][1] == "text/html"
    assert "<html" in message.alternatives[0][0]


def test_send_email_uses_explicit_sender_and_reply_to() -> None:
    mail.outbox.clear()

    send_email(
        subject="Hello",
        recipients=["a@example.com"],
        template="base",
        from_email="sender@example.com",
        reply_to=["reply@example.com"],
    )

    message = mail.outbox[0]
    assert message.from_email == "sender@example.com"
    assert message.reply_to == ["reply@example.com"]


def test_send_email_skips_when_no_recipients() -> None:
    mail.outbox.clear()

    assert send_email(subject="Nobody", recipients=[], template="base") == 0
    assert mail.outbox == []


@patch("utils.mail.EmailMultiAlternatives")
def test_send_email_propagates_smtp_failure(message_class: Any) -> None:
    message_class.return_value.send.side_effect = ConnectionError("boom")

    with pytest.raises(ConnectionError):
        send_email(subject="Boom", recipients=["a@example.com"], template="base")


def test_send_email_task_declares_retry_policy() -> None:
    assert send_email_task.max_retries == 3
    assert send_email_task.retry_backoff == 2
    assert ConnectionError in send_email_task.autoretry_for


def test_send_email_task_delegates_to_helper() -> None:
    mail.outbox.clear()

    assert send_email_task("Queued", ["a@example.com"], "base") == 1
    assert mail.outbox[0].subject == "Queued"
