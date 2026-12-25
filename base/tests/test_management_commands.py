# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import datetime
import importlib
from collections.abc import Generator
from smtplib import SMTPException
from time import time
from unittest import mock

import pytest
import requests
from django.apps import apps as django_apps
from django.contrib.auth.models import User
from django.contrib.auth.signals import user_logged_in
from django.core.mail import send_mail
from django.core.management import call_command
from django.template import TemplateSyntaxError
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.utils import timezone
from django_ses.models import SESStat
from freezegun import freeze_time

import metrics
from base.models import (
    Outline,
    OutlineOverview,
    Overview,
    Payment,
    Server,
    Stats,
    World,
)
from base.models.profile import Profile
from base.tests.test_utils.create_user import create_user
from base.views import analytics
from utils.database_update import WorldUpdateHandler


def test_create_servers_command(settings) -> None:
    Server.objects.all().delete()
    settings.TRIBAL_WARS_SUPPORTED_SERVERS = [
        ("plemiona.pl", "pl", "Europe/Warsaw"),
        ("tribalwars.net", "en", "Europe/London"),
        ("die-staemme.de", "de", "Europe/Berlin"),
        ("staemme.ch", "ch", "Europe/Zurich"),
        ("tribalwars.nl", "nl", "Europe/Amsterdam"),
        ("tribalwars.com.br", "br", "America/Sao_Paulo"),
        ("tribalwars.com.pt", "pt", "Europe/Lisbon"),
        ("divokekmeny.cz", "cs", "Europe/Prague"),
        ("triburile.ro", "ro", "Europe/Bucharest"),
        ("voynaplemyon.com", "ru", "Europe/Moscow"),
        ("fyletikesmaxes.gr", "gr", "Europe/Athens"),
        ("divoke-kmene.sk", "sk", "Europe/Bratislava"),
        ("klanhaboru.hu", "hu", "Europe/Budapest"),
        ("tribals.it", "it", "Europe/Rome"),
        ("klanlar.org", "tr", "Europe/Istanbul"),
        ("guerretribale.fr", "fr", "Europe/Paris"),
        ("guerrastribales.es", "es", "Europe/Madrid"),
        ("tribalwars.ae", "ae", "Asia/Dubai"),
        ("tribalwars.co.uk", "uk", "Europe/London"),
        ("tribalwars.us", "us", "America/New_York"),
    ]
    call_command("createservers")

    assert Server.objects.all().count() == len(settings.TRIBAL_WARS_SUPPORTED_SERVERS)

    for server in Server.objects.all():
        worlds: list[World] = list(World.objects.filter(server=server))
        assert len(worlds) == 1
        assert worlds[0].postfix == "Test"


def test_orphanedoutlineoverviewsdelete_no_delete_with_outline() -> None:
    Server.objects.create(
        dns="testserver",
        prefix="te",
    )
    world = World.objects.get(postfix="Test")
    outline = Outline.objects.create(
        name="",
        date=datetime.date.today(),
        world=world,
        owner=create_user("user", "password"),
    )
    OutlineOverview.objects.create(outline=outline)

    call_command("orphanedoutlineoverviewsdelete")

    assert OutlineOverview.objects.count() == 1


def test_orphanedoutlineoverviewsdelete_no_delete_with_overview() -> None:
    outline_overview = OutlineOverview.objects.create(outline=None)
    Overview.objects.create(
        outline_overview=outline_overview,
        outline=None,
        player="xxxx",
        token="abcd",
        table="xxxx",
        string="xxxx",
        deputy="xxxx",
        extended="xxxx",
    )

    call_command("orphanedoutlineoverviewsdelete")

    assert OutlineOverview.objects.count() == 1


def test_orphanedoutlineoverviewsdelete_delete() -> None:
    OutlineOverview.objects.create(outline=None)

    call_command("orphanedoutlineoverviewsdelete")

    assert OutlineOverview.objects.count() == 0


@pytest.mark.parametrize(
    "send_mail,mail_sent,user,mail_send_after",
    [
        (False, False, False, False),
        (True, True, False, True),
        (True, False, False, False),
        (False, True, False, True),
        (True, True, True, True),
        (True, False, True, True),
    ],
)
def test_missedemailssend_no_delete_with_overview(
    send_mail: bool, mail_sent: bool, user: bool, mail_send_after: bool
) -> None:
    user_acc = create_user("user", "password")

    payment = Payment.objects.create(
        amount=1,
        event_id="x",
        payment_date=datetime.date(2024, 10, 12),
        send_mail=send_mail,
        mail_sent=mail_sent,
        user=user_acc if user else None,
    )

    call_command("missedemailssend")

    payment.refresh_from_db()
    assert payment.mail_sent == mail_send_after


@freeze_time("2026-06-10 12:00:00")
def test_inactiveusersdelete_deletes_only_inactive_users_older_than_24_hours() -> None:
    current_time = timezone.now()

    old_inactive_user = User.objects.create_user(
        username="old_inactive_user",
        email="old_inactive_user@example.com",
        password="password",
        is_active=False,
    )
    recent_inactive_user = User.objects.create_user(
        username="recent_inactive_user",
        email="recent_inactive_user@example.com",
        password="password",
        is_active=False,
    )
    old_active_user = User.objects.create_user(
        username="old_active_user",
        email="old_active_user@example.com",
        password="password",
        is_active=True,
    )

    User.objects.filter(pk=old_inactive_user.pk).update(
        date_joined=current_time - datetime.timedelta(hours=24, seconds=1)
    )
    User.objects.filter(pk=recent_inactive_user.pk).update(
        date_joined=current_time - datetime.timedelta(hours=23, minutes=59, seconds=59)
    )
    User.objects.filter(pk=old_active_user.pk).update(
        date_joined=current_time - datetime.timedelta(hours=24, seconds=1)
    )

    call_command("inactiveusersdelete")

    assert not User.objects.filter(pk=old_inactive_user.pk).exists()
    assert User.objects.filter(pk=recent_inactive_user.pk).exists()
    assert User.objects.filter(pk=old_active_user.pk).exists()


@freeze_time("2026-08-24 12:00:00")
def test_processdeletedusers() -> None:
    active_user = User.objects.create_user(
        username="active_user",
        email="active_user@example.com",
        password="password",
        is_active=True,
    )
    removed_user_1d = User.objects.create_user(
        username="removed_user_1d",
        email="removed_user_1d@example.com",
        password="password",
        is_active=True,
    )
    removed_user_3d = User.objects.create_user(
        username="removed_user_3d",
        email="removed_user_3d@example.com",
        password="password",
        is_active=True,
    )

    profile_removed_user_1d: Profile = removed_user_1d.profile  # type: ignore
    profile_removed_user_3d: Profile = removed_user_3d.profile  # type: ignore

    profile_removed_user_1d.deleted_at = timezone.now()
    profile_removed_user_1d.deleted_at_exp = timezone.now() + datetime.timedelta(days=1)
    profile_removed_user_1d.save()

    profile_removed_user_3d.deleted_at = timezone.now()
    profile_removed_user_3d.deleted_at_exp = timezone.now() + datetime.timedelta(days=3)
    profile_removed_user_3d.save()

    call_command("processdeletedusers")

    assert User.objects.filter(pk=removed_user_3d.pk).exists()
    assert User.objects.filter(pk=profile_removed_user_1d.pk).exists()
    assert User.objects.filter(pk=active_user.pk).exists()

    with freeze_time("2026-08-25 11:59:00"):
        call_command("processdeletedusers")

        assert User.objects.filter(pk=removed_user_3d.pk).exists()
        assert User.objects.filter(pk=profile_removed_user_1d.pk).exists()
        assert User.objects.filter(pk=active_user.pk).exists()

    with freeze_time("2026-08-25 12:01:00"):
        call_command("processdeletedusers")

        assert User.objects.filter(pk=removed_user_3d.pk).exists()
        assert not User.objects.filter(pk=profile_removed_user_1d.pk).exists()
        assert User.objects.filter(pk=active_user.pk).exists()

    with freeze_time("2026-08-27 12:00:01"):
        call_command("processdeletedusers")

        assert not User.objects.filter(pk=removed_user_3d.pk).exists()
        assert not User.objects.filter(pk=profile_removed_user_1d.pk).exists()
        assert User.objects.filter(pk=active_user.pk).exists()


def test_updateworldsconfiguration(monkeypatch: pytest.MonkeyPatch) -> None:
    server = Server.objects.create(
        dns="testserver",
        prefix="te",
    )
    world = World.objects.create(
        server=server,
        postfix="1",
        paladin="inactive",
        archer="inactive",
        militia="active",
    )

    def fake_config_update(*args) -> None:
        world.archer = "active"
        world.save()

    monkeypatch.setattr(
        WorldUpdateHandler, "create_or_update_config", fake_config_update
    )

    call_command("updateworldsconfiguration")

    world.refresh_from_db()
    assert world.archer == "active"


def test_refreshplausiblescriptcache_updates_cache(
    monkeypatch: pytest.MonkeyPatch,
    settings,
) -> None:
    settings.PLAUSIBLE_DOMAIN = "https://plausible.example.com"
    settings.PLAUSIBLE_SCRIPT_PATH = "/js/script.js"

    class FakeResponse:
        content = b"console.log('plausible');"
        headers = {"Content-Type": "application/javascript"}

        def raise_for_status(self) -> None:
            return None

    cache_items: dict[str, dict[str, bytes | str | float]] = {}
    cache_timeouts: list[int | None] = []
    request_calls: list[tuple[str, tuple[float, int]]] = []

    def fake_get(url: str, timeout: tuple[float, int]) -> FakeResponse:
        request_calls.append((url, timeout))
        return FakeResponse()

    monkeypatch.setattr(analytics.requests, "get", fake_get)
    monkeypatch.setattr(analytics.cache, "get", cache_items.get)

    def fake_cache_set(key, value, timeout) -> None:
        cache_items[key] = value
        cache_timeouts.append(timeout)

    monkeypatch.setattr(analytics.cache, "set", fake_cache_set)

    call_command("refreshplausiblescriptcache")

    assert request_calls == [("https://plausible.example.com/js/script.js", (3.05, 10))]
    assert cache_timeouts == [None]
    assert cache_items[analytics.PLAUSIBLE_SCRIPT_CACHE_KEY]["content"] == (
        b"console.log('plausible');"
    )
    assert (
        cache_items[analytics.PLAUSIBLE_SCRIPT_CACHE_KEY]["content_type"]
        == "application/javascript"
    )


def test_refreshplausiblescriptcache_skips_fetch_when_cache_is_fresh(
    monkeypatch: pytest.MonkeyPatch,
    settings,
) -> None:
    settings.PLAUSIBLE_DOMAIN = "https://plausible.example.com"
    settings.PLAUSIBLE_SCRIPT_PATH = "/js/script.js"

    monkeypatch.setattr(
        analytics.cache,
        "get",
        lambda key: {
            "content": b"console.log('cached');",
            "content_type": "application/javascript",
            "refreshed_at": time(),
        },
    )
    monkeypatch.setattr(
        analytics.requests,
        "get",
        lambda *args, **kwargs: pytest.fail(
            "fresh cache should not trigger upstream fetch"
        ),
    )

    call_command("refreshplausiblescriptcache")


def test_refreshplausiblescriptcache_keeps_stale_cache_when_refresh_fails(
    monkeypatch: pytest.MonkeyPatch,
    settings,
) -> None:
    settings.PLAUSIBLE_DOMAIN = "https://plausible.example.com"
    settings.PLAUSIBLE_SCRIPT_PATH = "/js/script.js"

    monkeypatch.setattr(
        analytics.cache,
        "get",
        lambda key: {
            "content": b"console.log('cached');",
            "content_type": "application/javascript",
            "refreshed_at": 0.0,
        },
    )
    monkeypatch.setattr(
        analytics.requests,
        "get",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            requests.RequestException("upstream unavailable")
        ),
    )

    call_command("refreshplausiblescriptcache")


def test_sesstatistics___skipped_without_ses_backend(settings) -> None:
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    with mock.patch(
        "django_ses.management.commands.get_ses_statistics.boto3.client"
    ) as boto3_client:
        call_command("sesstatistics")

    boto3_client.assert_not_called()
    assert not SESStat.objects.exists()


def test_sesstatistics___saves_daily_stats(settings) -> None:
    settings.EMAIL_BACKEND = "django_ses.SESBackend"
    day = datetime.datetime(2026, 12, 16, tzinfo=datetime.UTC)
    stats = {
        "SendDataPoints": [
            {
                "Timestamp": day,
                "DeliveryAttempts": 10,
                "Bounces": 1,
                "Complaints": 0,
                "Rejects": 0,
            },
            {
                "Timestamp": day + datetime.timedelta(hours=1),
                "DeliveryAttempts": 5,
                "Bounces": 1,
                "Complaints": 1,
                "Rejects": 0,
            },
        ]
    }
    with mock.patch(
        "django_ses.management.commands.get_ses_statistics.boto3.client"
    ) as boto3_client:
        boto3_client.return_value.get_send_statistics.return_value = stats
        call_command("sesstatistics")

    stat = SESStat.objects.get(date=day.date())
    assert stat.delivery_attempts == 15
    assert stat.bounces == 2
    assert stat.complaints == 1


def _create_user_last_login(username: str, last_login: datetime.datetime) -> User:
    user = User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="password",
        is_active=True,
    )
    User.objects.filter(pk=user.pk).update(
        last_login=last_login, date_joined=last_login
    )
    return User.objects.select_related("profile").get(pk=user.pk)


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_warns_only_eligible_users(mailoutbox) -> None:
    now = timezone.now()
    old = now - datetime.timedelta(days=731)
    inactive = _create_user_last_login("inactive", old)
    recent = _create_user_last_login("recent", now - datetime.timedelta(days=729))
    staff = _create_user_last_login("staff", old)
    User.objects.filter(pk=staff.pk).update(is_staff=True)
    premium = _create_user_last_login("premium", old)
    Profile.objects.filter(user=premium).update(
        validity_date=timezone.localdate() + datetime.timedelta(days=1)
    )
    self_deleted = _create_user_last_login("self_deleted", old)
    Profile.objects.filter(user=self_deleted).update(deleted_at=now)
    never_logged = _create_user_last_login("never_logged", old)
    User.objects.filter(pk=never_logged.pk).update(last_login=None)

    call_command("inactiveaccountsremove")

    warned = set(
        Profile.objects.filter(inactivity_warning_sent_at=now).values_list(
            "user__username", flat=True
        )
    )
    assert warned == {"inactive", "never_logged"}
    assert len(mailoutbox) == 2
    assert {m.to[0] for m in mailoutbox} == {
        inactive.email,
        "never_logged@example.com",
    }
    for message in mailoutbox:
        body = message.alternatives[0][0]
        assert "<a" not in body
        assert "http" not in body
    assert User.objects.filter(pk=recent.pk).exists()

    call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 2


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_deletes_after_removal_days(mailoutbox) -> None:
    now = timezone.now()
    user = _create_user_last_login("inactive", now - datetime.timedelta(days=731))
    payment = Payment.objects.create(
        user=user,
        amount=10,
        payment_date=datetime.date(2024, 8, 1),
        new_date=datetime.date(2024, 9, 1),
        send_mail=False,
    )

    call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1

    # 23:59 Warsaw on day 6
    with freeze_time("2026-08-30 21:59:00"):
        call_command("inactiveaccountsdelete")
        assert User.objects.filter(pk=user.pk).exists()

    # 00:01 Warsaw on day 7
    with freeze_time("2026-08-30 22:01:00"):
        call_command("inactiveaccountsdelete")
        assert not User.objects.filter(pk=user.pk).exists()

    payment.refresh_from_db()
    assert payment.user is None
    assert len(mailoutbox) == 1


def test_inactiveaccountsremove_late_warning_deleted_on_removal_date(
    mailoutbox, no_sleep
) -> None:
    # friday 15:00:03, last retry of the day
    with freeze_time("2026-08-28 15:00:03"):
        user = _create_user_last_login(
            "inactive", timezone.now() - datetime.timedelta(days=731)
        )
        call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1
    assert "31 sierpnia 2026" not in mailoutbox[0].alternatives[0][0]
    assert "4 września 2026" in mailoutbox[0].alternatives[0][0]

    with freeze_time("2026-09-03 15:00:05"):
        call_command("inactiveaccountsdelete")
        assert User.objects.filter(pk=user.pk).exists()

    # next friday first run, earlier than the warning time of day
    with freeze_time("2026-09-04 12:00:01"):
        call_command("inactiveaccountsdelete")
        assert not User.objects.filter(pk=user.pk).exists()


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_login_after_warning_stops_removal(mailoutbox) -> None:
    now = timezone.now()
    user = _create_user_last_login("inactive", now - datetime.timedelta(days=731))

    call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1

    # login without signal, only the query check protects the account
    User.objects.filter(pk=user.pk).update(last_login=now + datetime.timedelta(days=1))

    with freeze_time("2026-09-01 12:00:00"):
        call_command("inactiveaccountsdelete")
        assert User.objects.filter(pk=user.pk).exists()


def test_inactiveaccountsremove_login_signal_clears_warning(client) -> None:
    user = _create_user_last_login(
        "inactive", timezone.now() - datetime.timedelta(days=731)
    )
    Profile.objects.filter(user=user).update(inactivity_warning_sent_at=timezone.now())

    assert client.login(username="inactive", password="password")

    profile = Profile.objects.get(user=user)
    assert profile.inactivity_warning_sent_at is None


def test_inactiveaccountsremove_respects_daily_email_limit(
    settings, mailoutbox
) -> None:
    settings.INACTIVE_ACCOUNT_MAX_EMAILS_PER_DAY = 2
    with freeze_time("2026-08-24 12:00:05"):
        old = timezone.now() - datetime.timedelta(days=731)
        for i in range(3):
            _create_user_last_login(f"inactive_{i}", old)
        call_command("inactiveaccountsremove")
        assert len(mailoutbox) == 2

    # 23:59 Warsaw, same day
    with freeze_time("2026-08-24 21:59:00"):
        call_command("inactiveaccountsremove")
        assert len(mailoutbox) == 2

    # next day first run, earlier time of day than yesterday's batch
    with freeze_time("2026-08-25 12:00:01"):
        call_command("inactiveaccountsremove")
        assert len(mailoutbox) == 3


INACTIVE_CMD = "base.management.commands.inactiveaccountsremove"


@pytest.fixture
def no_sleep() -> Generator[mock.MagicMock]:
    with mock.patch(f"{INACTIVE_CMD}.sleep") as sleep:
        yield sleep


def _inactive_errors() -> float:
    return metrics.ERRORS.labels("inactiveaccountsremove")._value.get()


def _warned_at(user: User) -> datetime.datetime | None:
    return Profile.objects.get(user=user).inactivity_warning_sent_at


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_email_content(settings, mailoutbox, no_sleep) -> None:
    user = _create_user_last_login(
        "inactive", timezone.now() - datetime.timedelta(days=731)
    )
    Profile.objects.filter(user=user).update(language="en")

    call_command("inactiveaccountsremove")

    assert len(mailoutbox) == 1
    message = mailoutbox[0]
    assert message.subject == "Plemiona-Planer.pl inactive account removal - inactive"
    assert message.to == ["inactive@example.com"]
    assert message.from_email == settings.DEFAULT_FROM_EMAIL
    assert message.body == ""
    body, mimetype = message.alternatives[0]
    assert mimetype == "text/html"
    assert "<b>inactive</b>" in body
    assert "has not been used since Aug. 23, 2024." in body
    assert "will be deleted on Aug. 31, 2026." in body
    assert settings.MAIN_DOMAIN in body
    no_sleep.assert_called_once_with(0.1)


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_marks_before_sending(no_sleep) -> None:
    user = _create_user_last_login(
        "inactive", timezone.now() - datetime.timedelta(days=731)
    )

    def send(*args, **kwargs) -> int:
        assert _warned_at(user) == timezone.now()
        return 1

    with mock.patch(f"{INACTIVE_CMD}.send_mail", side_effect=send) as send_mail:
        call_command("inactiveaccountsremove")

    assert send_mail.call_count == 1


def _fail_send_mail_raises(real):
    def send(*args, **kwargs):
        if kwargs["recipient_list"] == ["failing@example.com"]:
            raise SMTPException("smtp down")
        return real(*args, **kwargs)

    return mock.patch(f"{INACTIVE_CMD}.send_mail", side_effect=send)


def _fail_send_mail_returns_zero(real):
    def send(*args, **kwargs):
        if kwargs["recipient_list"] == ["failing@example.com"]:
            return 0
        return real(*args, **kwargs)

    return mock.patch(f"{INACTIVE_CMD}.send_mail", side_effect=send)


def _fail_render(real):
    def render(template, context):
        if context["user"].username == "failing":
            raise TemplateSyntaxError("broken template")
        return real(template, context)

    return mock.patch(f"{INACTIVE_CMD}.render_to_string", side_effect=render)


@pytest.mark.parametrize(
    "failure",
    [_fail_send_mail_raises, _fail_send_mail_returns_zero, _fail_render],
)
@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_failed_warning_is_never_retried(
    failure, mailoutbox, no_sleep
) -> None:
    now = timezone.now()
    failing = _create_user_last_login("failing", now - datetime.timedelta(days=732))
    ok = _create_user_last_login("ok", now - datetime.timedelta(days=731))
    errors_before = _inactive_errors()

    real = send_mail if failure is not _fail_render else render_to_string
    with failure(real):
        call_command("inactiveaccountsremove")

    assert _warned_at(failing) == now
    assert _warned_at(ok) == now
    assert [m.to for m in mailoutbox] == [["ok@example.com"]]
    assert _inactive_errors() == errors_before + 1
    assert no_sleep.call_count == 2

    # failure is gone, still no second attempt for anyone
    call_command("inactiveaccountsremove")
    with freeze_time("2026-08-25 13:00:00"):
        call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1
    assert no_sleep.call_count == 2
    assert _inactive_errors() == errors_before + 1

    with freeze_time("2026-08-31 12:01:00"):
        call_command("inactiveaccountsdelete")
    assert not User.objects.filter(pk__in=[failing.pk, ok.pk]).exists()


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_skips_user_claimed_by_other_run(
    mailoutbox, no_sleep
) -> None:
    now = timezone.now()
    first = _create_user_last_login("first", now - datetime.timedelta(days=732))
    claimed = _create_user_last_login("claimed", now - datetime.timedelta(days=731))
    claimed_at = now - datetime.timedelta(minutes=1)

    def send(*args, **kwargs) -> int:
        # concurrent run marks the next user while this one is sending
        Profile.objects.filter(user=claimed).update(
            inactivity_warning_sent_at=claimed_at
        )
        return send_mail(*args, **kwargs)

    with mock.patch(f"{INACTIVE_CMD}.send_mail", side_effect=send) as send_mock:
        call_command("inactiveaccountsremove")

    assert send_mock.call_count == 1
    assert [m.to for m in mailoutbox] == [["first@example.com"]]
    assert _warned_at(first) == now
    assert _warned_at(claimed) == claimed_at
    assert no_sleep.call_count == 1


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_failed_warnings_count_to_daily_limit(
    settings, no_sleep
) -> None:
    settings.INACTIVE_ACCOUNT_MAX_EMAILS_PER_DAY = 2
    old = timezone.now() - datetime.timedelta(days=731)
    users = [_create_user_last_login(f"inactive_{i}", old) for i in range(3)]

    with mock.patch(
        f"{INACTIVE_CMD}.send_mail", side_effect=SMTPException("smtp down")
    ) as send_mail_mock:
        call_command("inactiveaccountsremove")
        call_command("inactiveaccountsremove")

    assert send_mail_mock.call_count == 2
    assert [_warned_at(u) is not None for u in users] == [True, True, False]


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_warns_oldest_first(
    settings, mailoutbox, no_sleep
) -> None:
    settings.INACTIVE_ACCOUNT_MAX_EMAILS_PER_DAY = 3
    now = timezone.now()
    _create_user_last_login("old", now - datetime.timedelta(days=731))
    _create_user_last_login("oldest", now - datetime.timedelta(days=900))
    never_logged = _create_user_last_login(
        "never_logged", now - datetime.timedelta(days=731)
    )
    User.objects.filter(pk=never_logged.pk).update(last_login=None)
    _create_user_last_login("older", now - datetime.timedelta(days=800))

    call_command("inactiveaccountsremove")

    assert [m.to[0] for m in mailoutbox] == [
        "never_logged@example.com",
        "oldest@example.com",
        "older@example.com",
    ]


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_excluded_users(mailoutbox, no_sleep) -> None:
    now = timezone.now()
    old = now - datetime.timedelta(days=731)
    superuser = _create_user_last_login("superuser", old)
    User.objects.filter(pk=superuser.pk).update(is_superuser=True)
    disabled = _create_user_last_login("disabled", old)
    User.objects.filter(pk=disabled.pk).update(is_active=False)
    premium_today = _create_user_last_login("premium_today", old)
    Profile.objects.filter(user=premium_today).update(
        validity_date=timezone.localdate()
    )
    premium_expired = _create_user_last_login("premium_expired", old)
    Profile.objects.filter(user=premium_expired).update(
        validity_date=timezone.localdate() - datetime.timedelta(days=1)
    )
    joined_recently = _create_user_last_login("joined_recently", old)
    User.objects.filter(pk=joined_recently.pk).update(
        last_login=None, date_joined=now - datetime.timedelta(days=729)
    )

    call_command("inactiveaccountsremove")

    assert [m.to[0] for m in mailoutbox] == ["premium_expired@example.com"]

    with freeze_time("2026-09-01 12:00:00"):
        call_command("inactiveaccountsdelete")
    assert set(User.objects.values_list("username", flat=True)) == {
        "superuser",
        "disabled",
        "premium_today",
        "joined_recently",
    }


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_not_deleted_when_premium_or_deleted_after_warning(
    mailoutbox, no_sleep
) -> None:
    old = timezone.now() - datetime.timedelta(days=731)
    premium = _create_user_last_login("premium", old)
    self_deleted = _create_user_last_login("self_deleted", old)

    call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 2

    Profile.objects.filter(user=premium).update(
        validity_date=timezone.localdate() + datetime.timedelta(days=30)
    )
    Profile.objects.filter(user=self_deleted).update(deleted_at=timezone.now())

    with freeze_time("2026-09-01 12:00:00"):
        call_command("inactiveaccountsdelete")
    assert User.objects.filter(pk__in=[premium.pk, self_deleted.pk]).count() == 2
    assert len(mailoutbox) == 2


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_never_logged_user_deleted(mailoutbox, no_sleep) -> None:
    user = _create_user_last_login(
        "never_logged", timezone.now() - datetime.timedelta(days=731)
    )
    User.objects.filter(pk=user.pk).update(last_login=None)

    call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1
    # date_joined used when last_login is empty, profile default language pl
    assert "nie było używane od 23 sierpnia 2024." in mailoutbox[0].alternatives[0][0]

    with freeze_time("2026-08-31 12:01:00"):
        call_command("inactiveaccountsdelete")
    assert not User.objects.filter(pk=user.pk).exists()


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_warns_again_after_new_inactivity(
    mailoutbox, no_sleep
) -> None:
    user = _create_user_last_login(
        "inactive", timezone.now() - datetime.timedelta(days=731)
    )
    call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1

    # login without signal, warning timestamp stays older than last_login
    User.objects.filter(pk=user.pk).update(
        last_login=timezone.now() + datetime.timedelta(days=1)
    )

    with freeze_time("2027-08-24 12:00:00"):
        call_command("inactiveaccountsremove")
    assert len(mailoutbox) == 1

    with freeze_time("2028-08-25 12:01:00"):
        call_command("inactiveaccountsremove")
        call_command("inactiveaccountsremove")
        assert len(mailoutbox) == 2
        assert _warned_at(user) == timezone.now()

    with freeze_time("2028-09-01 12:02:00"):
        call_command("inactiveaccountsdelete")
    assert not User.objects.filter(pk=user.pk).exists()
    assert len(mailoutbox) == 2


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_nothing_to_do(mailoutbox, no_sleep) -> None:
    _create_user_last_login("active", timezone.now())
    errors_before = _inactive_errors()

    call_command("inactiveaccountsremove")

    assert len(mailoutbox) == 0
    no_sleep.assert_not_called()
    assert _inactive_errors() == errors_before
    assert User.objects.filter(username="active").exists()


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsdelete_sends_no_mail(mailoutbox, no_sleep) -> None:
    user = _create_user_last_login(
        "inactive", timezone.now() - datetime.timedelta(days=731)
    )
    call_command("inactiveaccountsdelete")
    assert len(mailoutbox) == 0
    assert _warned_at(user) is None


def test_user_delete_anonymizes_stats() -> None:
    user = _create_user_last_login("stats_owner", timezone.now())
    Stats.objects.create(
        outline_pk=1, owner_name="stats_owner", world="pl1", premium_user=False
    )
    Stats.objects.create(
        outline_pk=2, owner_name="other", world="pl1", premium_user=False
    )

    user.delete()

    assert set(Stats.objects.values_list("owner_name", flat=True)) == {"", "other"}


def test_login_updates_profile_language() -> None:
    user = _create_user_last_login("lang_user", timezone.now())
    request = RequestFactory().get("/")
    request.LANGUAGE_CODE = "hu"  # type: ignore

    user_logged_in.send(sender=User, request=request, user=user)

    assert Profile.objects.get(user=user).language == "hu"


@freeze_time("2026-08-24 12:00:00")
def test_inactiveaccountsremove_uses_profile_language(mailoutbox) -> None:
    user = _create_user_last_login(
        "inactive", timezone.now() - datetime.timedelta(days=731)
    )
    Profile.objects.filter(user=user).update(language="pl")

    call_command("inactiveaccountsremove")

    assert len(mailoutbox) == 1
    assert "Nie musisz nic robić." in mailoutbox[0].alternatives[0][0]


def test_migration_fill_profile_language() -> None:
    migration = importlib.import_module("base.migrations.0131_profile_language")
    de_server = Server.objects.create(dns="die-staemme.de", prefix="de")
    ro_server = Server.objects.create(dns="triburile.ro", prefix="ro")

    from_server = _create_user_last_login("from_server", timezone.now())
    from_payment = _create_user_last_login("from_payment", timezone.now())
    old_payment = _create_user_last_login("old_payment", timezone.now())
    old_payment_eur = _create_user_last_login("old_payment_eur", timezone.now())
    fallback = _create_user_last_login("fallback", timezone.now())
    Profile.objects.filter(
        user__in=[from_server, from_payment, old_payment, old_payment_eur]
    ).update(server=de_server)
    Profile.objects.filter(user=fallback).update(server=ro_server)
    Profile.objects.update(language="pl")

    for i, (user, language, currency, day) in enumerate(
        [
            (from_payment, "hu", "HUF", datetime.date(2023, 1, 1)),
            (from_payment, "cs", "CZK", datetime.date(2024, 1, 1)),
            (old_payment, "en", "PLN", datetime.date(2022, 1, 1)),
            (old_payment_eur, "en", "EUR", datetime.date(2022, 1, 1)),
        ]
    ):
        Payment.objects.create(
            user=user,
            amount=10,
            language=language,
            currency=currency,
            payment_date=day,
            event_id=f"evt_{i}",
            send_mail=False,
        )

    migration.fill_profile_language(django_apps, None)

    languages = dict(Profile.objects.values_list("user__username", "language"))
    assert languages["from_server"] == "de"
    assert languages["from_payment"] == "cs"
    assert languages["old_payment"] == "pl"
    assert languages["old_payment_eur"] == "en"
    assert Payment.objects.get(user=old_payment).language == "pl"
    assert languages["fallback"] == "pl"
