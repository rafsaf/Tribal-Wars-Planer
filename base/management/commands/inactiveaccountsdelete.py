# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import logging
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import F, Q
from django.utils import timezone

from base.management.commands.inactiveaccountsremove import inactive_candidates
from base.management.commands.utils import job_logs_and_metrics

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Delete inactive accounts warned more than removal days ago"

    @job_logs_and_metrics(log)
    def handle(self, *args, **options) -> None:
        now = timezone.now()
        # by local date, same as removal_date in the email
        removal_day = timezone.localdate(now) - timedelta(
            days=settings.INACTIVE_ACCOUNT_REMOVAL_DAYS
        )
        expired = inactive_candidates(now).filter(
            Q(last_login__isnull=True)
            | Q(last_login__lt=F("profile__inactivity_warning_sent_at")),
            profile__inactivity_warning_sent_at__date__lte=removal_day,
        )
        deleted = expired.delete()
        log.info(deleted)
