# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import logging

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from base.management.commands.utils import job_logs_and_metrics

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Store Amazon SES sending statistics shown in admin"

    @job_logs_and_metrics(log)
    def handle(self, *args, **options) -> None:
        if settings.EMAIL_BACKEND != "django_ses.SESBackend":
            log.info("SES statistics skipped because SES email backend is not used")
            return

        call_command("get_ses_statistics")
