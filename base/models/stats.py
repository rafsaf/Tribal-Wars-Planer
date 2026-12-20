# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from django.db import models

from base.models.outline import Outline
from tribal_wars_planer.fetch_error_manager import FetchErrorManager


class Stats(models.Model):
    outline = models.ForeignKey(
        Outline, on_delete=models.SET_NULL, null=True, blank=True
    )
    outline_pk = models.IntegerField()
    owner_name = models.CharField(max_length=300, db_index=True)
    created = models.DateTimeField(auto_now_add=True)
    world = models.CharField(max_length=50)
    premium_user = models.BooleanField()
    off_troops = models.IntegerField(default=0)
    deff_troops = models.IntegerField(default=0)
    real_targets = models.IntegerField(default=0)
    fake_targets = models.IntegerField(default=0)
    ruin_targets = models.IntegerField(default=0)
    troops_refreshed = models.IntegerField(default=0)
    outline_written = models.IntegerField(default=0)
    available_troops = models.IntegerField(default=0)
    date_change = models.IntegerField(default=0)
    settings_change = models.IntegerField(default=0)
    night_change = models.IntegerField(default=0)
    ruin_change = models.IntegerField(default=0)
    building_order_change = models.IntegerField(default=0)
    time_created = models.IntegerField(default=0)
    go_back_clicked = models.IntegerField(default=0)
    finish_outline_clicked = models.IntegerField(default=0)
    overview_visited = models.IntegerField(default=0)
    outline_duplicated = models.IntegerField(default=0)

    objects = FetchErrorManager()

    class Meta:
        verbose_name = "Statistic"
        verbose_name_plural = "Statistics"
