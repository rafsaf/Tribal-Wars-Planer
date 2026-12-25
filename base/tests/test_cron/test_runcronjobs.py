# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import datetime
import signal
from collections.abc import Generator
from unittest import mock

import pytest
import schedule
from django.core.management import call_command
from freezegun import freeze_time

from base.management.commands import runcronjobs

MODULE = "base.management.commands.runcronjobs"


@pytest.fixture(autouse=True)
def clean_scheduler() -> Generator[None]:
    schedule.clear()
    runcronjobs.exit_event.clear()
    with mock.patch(f"{MODULE}.signal.signal"):
        yield
    schedule.clear()
    runcronjobs.exit_event.clear()


def _run_cronjobs(stop_after_waits: int = 0) -> mock.MagicMock:
    waits = 0

    def wait(timeout: float) -> bool:
        nonlocal waits
        waits += 1
        if waits > stop_after_waits:
            runcronjobs.exit_event.set()
        return runcronjobs.exit_event.is_set()

    with (
        mock.patch(f"{MODULE}.call_command") as command,
        mock.patch.object(runcronjobs.exit_event, "wait", side_effect=wait),
    ):
        if stop_after_waits == 0:
            runcronjobs.exit_event.set()
        call_command("runcronjobs")
    return command


def _jobs(command_name: str) -> list[schedule.Job]:
    return [
        job
        for job in schedule.jobs
        if job.job_func.keywords.get("command_name") == command_name  # type: ignore
    ]


def test_runcronjobs___startup_commands_and_jobs_registered() -> None:
    command = _run_cronjobs()

    assert [c.args[0] for c in command.call_args_list] == [
        "dbupdate",
        "refreshplausiblescriptcache",
    ]
    names = {job.job_func.keywords["command_name"] for job in schedule.jobs}  # type: ignore
    assert names == {
        "dbupdate",
        "outdateoverviewsdelete",
        "outdateoutlinedelete",
        "orphanedoutlineoverviewsdelete",
        "inactiveusersdelete",
        "processdeletedusers",
        "inactiveaccountsremove",
        "inactiveaccountsdelete",
        "refreshplausiblescriptcache",
        "sesstatistics",
        "calculatepaymentfee",
        "worldlastupdate",
        "missedemailssend",
        "updateworldsconfiguration",
    }


def test_runcronjobs___fetchnewworlds_only_when_enabled(settings) -> None:
    settings.WORLD_UPDATE_FETCH_ALL = False
    _run_cronjobs()
    assert _jobs("fetchnewworlds") == []

    schedule.clear()
    runcronjobs.exit_event.clear()
    settings.WORLD_UPDATE_FETCH_ALL = True
    _run_cronjobs()
    assert len(_jobs("fetchnewworlds")) == 1


def test_runcronjobs___inactiveaccountsremove_registered_on_weekdays_12_to_15() -> None:
    _run_cronjobs()

    jobs = _jobs("inactiveaccountsremove")
    assert len(jobs) == 20
    assert {(job.start_day, job.at_time) for job in jobs} == {
        (day, datetime.time(hour, 0))
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday")
        for hour in range(12, 16)
    }


def test_runcronjobs___inactiveaccountsdelete_registered_daily_at_12() -> None:
    _run_cronjobs()

    jobs = _jobs("inactiveaccountsdelete")
    assert len(jobs) == 1
    assert jobs[0].unit == "days"
    assert jobs[0].at_time == datetime.time(12, 0)


def test_runcronjobs___inactiveaccountsremove_runs_once_per_business_hour() -> None:
    fired: list[datetime.datetime] = []

    def run_now(job_func, **kwargs) -> None:
        if kwargs["command_name"] == "inactiveaccountsremove":
            fired.append(datetime.datetime.now())

    # saturday
    with (
        freeze_time("2026-12-19 00:00:00") as frozen,
        mock.patch(f"{MODULE}.run_threaded", run_now),
    ):
        _run_cronjobs()
        # until next tuesday 00:00, 60s ticks
        for _ in range(10 * 24 * 60):
            frozen.tick(60)
            schedule.run_pending()

    expected = [
        datetime.datetime(2026, 12, day, hour, 0)
        for day in (21, 22, 23, 28)
        for hour in range(12, 16)
    ]
    # 24 and 25 dec are public holidays
    assert fired == expected


@pytest.mark.parametrize(
    ("day", "holiday"),
    [
        (datetime.date(2026, 12, 25), True),
        (datetime.date(2027, 1, 1), True),
        (datetime.date(2026, 4, 3), True),
        (datetime.date(2026, 4, 6), True),
        (datetime.date(2026, 5, 14), True),
        (datetime.date(2026, 5, 25), True),
        (datetime.date(2026, 6, 4), True),
        (datetime.date(2027, 5, 6), True),
        (datetime.date(2027, 5, 17), True),
        (datetime.date(2027, 5, 27), True),
        (datetime.date(2026, 1, 6), True),
        (datetime.date(2027, 5, 3), True),
        (datetime.date(2026, 8, 15), True),
        (datetime.date(2027, 11, 1), True),
        (datetime.date(2026, 11, 11), True),
        (datetime.date(2026, 4, 7), False),
        (datetime.date(2026, 5, 15), False),
        (datetime.date(2026, 12, 28), False),
    ],
)
def test_is_public_holiday(day: datetime.date, holiday: bool) -> None:
    assert runcronjobs.is_public_holiday(day) is holiday


def test_runcronjobs___loop_runs_pending_until_exit() -> None:
    with mock.patch(f"{MODULE}.schedule.run_pending") as run_pending:
        _run_cronjobs(stop_after_waits=3)
    assert run_pending.call_count == 4


@pytest.mark.parametrize("failing", ["dbupdate", "refreshplausiblescriptcache"])
def test_runcronjobs___startup_command_failure_does_not_stop(failing: str) -> None:
    def fail(name: str, **kwargs) -> None:
        if name == failing:
            raise RuntimeError("boom")

    with (
        mock.patch(f"{MODULE}.call_command", side_effect=fail),
        mock.patch(f"{MODULE}.log") as log,
    ):
        runcronjobs.exit_event.set()
        call_command("runcronjobs")

    assert log.warning.call_count == 1
    assert len(_jobs("inactiveaccountsremove")) == 20


def test_runcronjobs___unexpected_error_logged() -> None:
    with (
        mock.patch(f"{MODULE}.schedule.every", side_effect=RuntimeError("boom")),
        mock.patch(f"{MODULE}.metrics.ERRORS") as errors,
        mock.patch(f"{MODULE}.log") as log,
    ):
        call_command("runcronjobs")

    log.error.assert_called_once_with("task runcronjobs failed: boom")
    errors.labels.assert_called_once_with("task_runcronjobs")


def test_runcronjobs___quit_sets_exit_event() -> None:
    runcronjobs.quit(signal.SIGTERM, None)
    assert runcronjobs.exit_event.is_set()
