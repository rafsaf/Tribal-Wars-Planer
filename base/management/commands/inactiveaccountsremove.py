# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import logging
from datetime import datetime, timedelta
from time import sleep

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.db.models import F, Q
from django.template.loader import render_to_string
from django.utils import timezone, translation

import metrics
from base.management.commands.utils import job_logs_and_metrics
from base.models import Profile

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Warn and then delete accounts inactive for a long time"

    @job_logs_and_metrics(log)
    def handle(self, *args, **options) -> None:
        now = timezone.now()
        inactive_before = now - timedelta(days=settings.INACTIVE_ACCOUNT_AFTER_DAYS)
        # by local date, same as removal_date in the email
        removal_day = timezone.localdate(now) - timedelta(
            days=settings.INACTIVE_ACCOUNT_REMOVAL_DAYS
        )

        candidates = User.objects.filter(
            Q(last_login__lt=inactive_before)
            | Q(last_login__isnull=True, date_joined__lt=inactive_before),
            is_active=True,
            is_staff=False,
            is_superuser=False,
            profile__deleted_at__isnull=True,
        ).exclude(profile__validity_date__gte=timezone.localdate())

        expired = candidates.filter(
            Q(last_login__isnull=True)
            | Q(last_login__lt=F("profile__inactivity_warning_sent_at")),
            profile__inactivity_warning_sent_at__date__lte=removal_day,
        )
        deleted = expired.delete()
        log.info(deleted)

        sent_today = Profile.objects.filter(
            inactivity_warning_sent_at__date=timezone.localdate(now)
        ).count()
        limit = settings.INACTIVE_ACCOUNT_MAX_EMAILS_PER_DAY - sent_today
        if limit <= 0:
            return

        to_warn = (
            candidates.filter(
                Q(profile__inactivity_warning_sent_at__isnull=True)
                | Q(profile__inactivity_warning_sent_at__lt=F("last_login"))
            )
            .select_related("profile")
            .order_by(F("last_login").asc(nulls_first=True), "pk")[:limit]
        )

        for user in to_warn:
            # mark as warned before sending, so the email is never sent twice
            marked = Profile.objects.filter(
                Q(inactivity_warning_sent_at__isnull=True)
                | Q(inactivity_warning_sent_at__lt=F("user__last_login")),
                pk=user.profile.pk,  # type: ignore
            ).update(inactivity_warning_sent_at=now)
            if not marked:
                continue
            try:
                sent = self.send_warning(user, now)
            except Exception as e:
                sent = 0
                log.error("failed to send inactivity warning to %s: %s", user.pk, e)
            if not sent:
                log.error("inactivity warning not sent to %s", user.pk)
                metrics.ERRORS.labels("inactiveaccountsremove").inc()
            sleep(0.1)

    def send_warning(self, user: User, now: datetime) -> int:
        profile: Profile = user.profile  # type: ignore
        context = {
            "user": user,
            "last_activity": timezone.localdate(user.last_login or user.date_joined),
            "removal_date": timezone.localdate(
                now + timedelta(days=settings.INACTIVE_ACCOUNT_REMOVAL_DAYS)
            ),
            "domain": settings.MAIN_DOMAIN,
        }
        with translation.override(profile.language):
            title = render_to_string("email_inactive_account_title.html", context)
            msg_html = render_to_string("email_inactive_account_body.html", context)
        return send_mail(
            title.strip(),
            "",
            from_email=None,
            recipient_list=[user.email],
            html_message=msg_html,
        )
