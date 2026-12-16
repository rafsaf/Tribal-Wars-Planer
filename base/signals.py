# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import datetime
import logging

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django_ses import signals as ses_signals
lazy from dateutil.relativedelta import relativedelta

import metrics
from base.emails import send_payment_email
from base.models import Payment, Profile, Server
from utils.basic import create_test_world

log = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        default_server = Server.objects.get_or_create(dns="plemiona.pl", prefix="pl")[0]
        Profile.objects.create(user=instance, server=default_server)
    else:
        instance.profile.save()


@receiver(post_save, sender=Server)
def new_server_create_test_world(sender, instance, created, **kwargs):
    if created:
        create_test_world(server=instance)


@receiver(post_save, sender=Payment)
def handle_payment(sender, instance: Payment, created: bool, **kwargs) -> None:
    if instance.new_date is not None:
        log.info("payment instance %s already is completed", instance)
    else:
        with transaction.atomic():
            instance = (
                Payment.objects.select_related("user")
                .select_for_update(of=("self",))
                .get(pk=instance.pk)
            )
            if instance.new_date is not None:
                log.info("payment instance %s already is completed", instance)
                return

            user = instance.user
            if user is None:
                log.critical("payment user is none, cannot proceed: %s", instance)
                metrics.ERRORS.labels("handle_payment").inc()
                return

            user_profile: Profile = Profile.objects.get(user=user)

            current_date: datetime.date = timezone.localdate()
            relative_months: relativedelta = relativedelta(months=instance.months)
            day: relativedelta = relativedelta(days=1)
            if user_profile.validity_date is None:
                user_profile.validity_date = current_date + relative_months + day
            elif user_profile.validity_date <= current_date:
                user_profile.validity_date = current_date + relative_months + day
            else:
                user_profile.validity_date = (
                    user_profile.validity_date + relative_months + day
                )

            if instance.send_mail:
                try:
                    send_payment_email(payment=instance, user=user)
                except Exception as e:
                    log.critical("unexpected error in send_payment_email: %s", e)
                    metrics.ERRORS.labels("handle_payment").inc()
                else:
                    instance.mail_sent = True

            instance.new_date = user_profile.validity_date
            user_profile.save()
            instance.save()


@receiver(ses_signals.message_sent)
def ses_message_sent(sender, message, **kwargs) -> None:
    metrics.EMAILS.labels("sent").inc()
    log.info(
        "ses sent message_id=%s to=%s",
        message.extra_headers.get("message_id"),
        ",".join(message.recipients()),
    )


@receiver(ses_signals.delivery_received)
def ses_delivery_received(sender, mail_obj, delivery_obj, **kwargs) -> None:
    metrics.EMAILS.labels("delivery").inc()


@receiver(ses_signals.bounce_received)
def ses_bounce_received(sender, mail_obj, bounce_obj, **kwargs) -> None:
    metrics.EMAILS.labels("bounce").inc()
    log.warning(
        "ses bounce type=%s/%s message_id=%s to=%s",
        bounce_obj.get("bounceType"),
        bounce_obj.get("bounceSubType"),
        (mail_obj or {}).get("messageId"),
        ",".join(
            r.get("emailAddress", "") for r in bounce_obj.get("bouncedRecipients", [])
        ),
    )


@receiver(ses_signals.complaint_received)
def ses_complaint_received(sender, mail_obj, complaint_obj, **kwargs) -> None:
    metrics.EMAILS.labels("complaint").inc()
    log.warning(
        "ses complaint type=%s message_id=%s to=%s",
        complaint_obj.get("complaintFeedbackType"),
        (mail_obj or {}).get("messageId"),
        ",".join(
            r.get("emailAddress", "")
            for r in complaint_obj.get("complainedRecipients", [])
        ),
    )
