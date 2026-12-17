# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import base64
import datetime
import json
from unittest import mock

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from django.core.mail import EmailMessage
from django.test import RequestFactory, override_settings
from django_ses import signals as ses_signals
from django_ses.models import BlacklistedEmail
from django_ses.utils import clear_cert_cache
from django_ses.views import SESEventWebhookView

import metrics


def email_metric(event: str) -> float:
    return metrics.EMAILS.labels(event)._value.get()


def test_ses_message_sent___counts():
    before = email_metric("sent")

    ses_signals.message_sent.send(
        sender=None, message=EmailMessage("subject", "body", to=["user@example.com"])
    )

    assert email_metric("sent") == before + 1


def test_ses_delivery_received___counts():
    before = email_metric("delivery")

    ses_signals.delivery_received.send(
        sender=None, mail_obj={}, delivery_obj={}, raw_message=b""
    )

    assert email_metric("delivery") == before + 1


def test_ses_bounce_received___counts_and_saves_permanent_bounce():
    before = email_metric("bounce")

    ses_signals.bounce_received.send(
        sender=None,
        mail_obj={"messageId": "msg-1"},
        bounce_obj={
            "bounceType": "Permanent",
            "bounceSubType": "Suppressed",
            "bouncedRecipients": [{"emailAddress": "User@Example.com"}],
        },
        raw_message=b"",
    )

    assert email_metric("bounce") == before + 1
    blacklisted = BlacklistedEmail.objects.get(email="user@example.com")
    assert "Suppressed" in blacklisted.reason


def test_ses_bounce_received___transient_bounce_not_saved():
    ses_signals.bounce_received.send(
        sender=None,
        mail_obj={"messageId": "msg-2"},
        bounce_obj={
            "bounceType": "Transient",
            "bounceSubType": "MailboxFull",
            "bouncedRecipients": [{"emailAddress": "user@example.com"}],
        },
        raw_message=b"",
    )

    assert not BlacklistedEmail.objects.exists()


def test_ses_complaint_received___counts_and_saves():
    before = email_metric("complaint")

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
    assert BlacklistedEmail.objects.filter(email="user@example.com").exists()


TOPIC_ARN = "arn:aws:sns:eu-central-1:123456789012:twp-ses-events"
CERT_URL = "https://sns.eu-central-1.amazonaws.com/SimpleNotificationService-abc123.pem"
SUBSCRIBE_URL = (
    "https://sns.eu-central-1.amazonaws.com/?Action=ConfirmSubscription&Token=t"
)


def signed_subscription_confirmation(topic_arn: str) -> tuple[dict, bytes]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "sns.amazonaws.com")])
    now = datetime.datetime.now(datetime.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    notification = {
        "Type": "SubscriptionConfirmation",
        "MessageId": "msg-id",
        "Token": "t",
        "TopicArn": topic_arn,
        "Message": "You have chosen to subscribe to the topic",
        "SubscribeURL": SUBSCRIBE_URL,
        "Timestamp": "2026-12-17T10:00:00.000Z",
        "SignatureVersion": "1",
        "SigningCertURL": CERT_URL,
    }
    sign_bytes = "".join(
        f"{field}\n{notification[field]}\n"
        for field in [
            "Message",
            "MessageId",
            "SubscribeURL",
            "Timestamp",
            "Token",
            "TopicArn",
            "Type",
        ]
    ).encode()
    notification["Signature"] = base64.b64encode(
        key.sign(sign_bytes, padding.PKCS1v15(), hashes.SHA1())
    ).decode()
    return notification, cert.public_bytes(serialization.Encoding.PEM)


def post_to_webhook(notification: dict, cert_pem: bytes):
    clear_cert_cache()
    request = RequestFactory().post(
        "/api/ses-webhook/",
        data=json.dumps(notification),
        content_type="text/plain; charset=UTF-8",
    )
    with (
        mock.patch("requests.get") as requests_get,
        mock.patch("django_ses.utils.sns.urlopen") as urlopen,
    ):
        requests_get.return_value.content = cert_pem
        response = SESEventWebhookView.as_view()(request)
    return response, urlopen


@override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=[TOPIC_ARN])
def test_ses_webhook___confirms_signed_subscription():
    notification, cert_pem = signed_subscription_confirmation(TOPIC_ARN)

    response, urlopen = post_to_webhook(notification, cert_pem)

    assert response.status_code == 200
    urlopen.assert_called_once_with(SUBSCRIBE_URL)


@override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=[TOPIC_ARN])
def test_ses_webhook___rejects_untrusted_topic():
    notification, cert_pem = signed_subscription_confirmation(
        "arn:aws:sns:eu-central-1:999999999999:someone-else"
    )

    response, urlopen = post_to_webhook(notification, cert_pem)

    assert response.status_code == 400
    urlopen.assert_not_called()
