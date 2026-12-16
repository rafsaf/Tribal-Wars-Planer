# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import logging

import pytest
from django.core.mail import EmailMessage
from django_ses import signals as ses_signals

import metrics


def email_metric(event: str) -> float:
    return metrics.EMAILS.labels(event)._value.get()


def test_ses_message_sent___logs_and_counts(caplog: pytest.LogCaptureFixture):
    message = EmailMessage("subject", "body", to=["user@example.com"])
    message.extra_headers["message_id"] = "msg-1"
    before = email_metric("sent")

    with caplog.at_level(logging.INFO, logger="base.signals"):
        ses_signals.message_sent.send(sender=None, message=message)

    assert email_metric("sent") == before + 1
    assert "message_id=msg-1 to=user@example.com" in caplog.text


def test_ses_bounce_received___logs_and_counts(caplog: pytest.LogCaptureFixture):
    before = email_metric("bounce")

    with caplog.at_level(logging.WARNING, logger="base.signals"):
        ses_signals.bounce_received.send(
            sender=None,
            mail_obj={"messageId": "msg-2"},
            bounce_obj={
                "bounceType": "Permanent",
                "bounceSubType": "Suppressed",
                "bouncedRecipients": [{"emailAddress": "user@example.com"}],
            },
            raw_message=b"",
        )

    assert email_metric("bounce") == before + 1
    assert (
        "ses bounce type=Permanent/Suppressed message_id=msg-2 to=user@example.com"
        in caplog.text
    )


def test_ses_complaint_received___logs_and_counts(caplog: pytest.LogCaptureFixture):
    before = email_metric("complaint")

    with caplog.at_level(logging.WARNING, logger="base.signals"):
        ses_signals.complaint_received.send(
            sender=None,
            mail_obj={"messageId": "msg-3"},
            complaint_obj={
                "complaintFeedbackType": "abuse",
                "complainedRecipients": [{"emailAddress": "user@example.com"}],
            },
            raw_message=b"",
        )

    assert email_metric("complaint") == before + 1
    assert (
        "ses complaint type=abuse message_id=msg-3 to=user@example.com" in caplog.text
    )


def test_ses_delivery_received___counts():
    before = email_metric("delivery")

    ses_signals.delivery_received.send(
        sender=None, mail_obj={}, delivery_obj={}, raw_message=b""
    )

    assert email_metric("delivery") == before + 1
