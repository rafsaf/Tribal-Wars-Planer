# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import re

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation
from django_registration.signals import user_registered

from base.forms import EMAIL_SEND_LIMIT, EMAIL_SEND_LIMIT_ERROR
from base.models import Profile

LOCMEM_CACHE = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


def create_inactive_user(username: str, email: str) -> User:
    user = User.objects.create_user(username=username, email=email, password="x")
    user.is_active = False
    user.save()
    return user


class Registration(TestCase):
    def register(self, username: str, email: str, language: str = "en"):
        with translation.override(language):
            url = reverse("django_registration_register")
        return self.client.post(
            url,
            data={
                "username": username,
                "email": email,
                "password1": "S0me-strong-passw0rd!",
                "password2": "S0me-strong-passw0rd!",
            },
        )

    def test_register___creates_inactive_user_and_sends_email(self):
        response = self.register("newuser", "new@example.com")

        assert response.status_code == 302
        assert getattr(response, "url") == reverse("django_registration_complete")
        user = User.objects.get(username="newuser")
        assert not user.is_active
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ["new@example.com"]

    def test_register___saves_request_language_in_profile(self):
        for language in ("hu", "en", "pt-br"):
            response = self.register(
                f"user_{language}", f"{language}@example.com", language
            )

            assert response.status_code == 302
            profile = Profile.objects.get(user__username=f"user_{language}")
            assert profile.language == language

    def test_register___language_kept_after_activation(self):
        self.register("newuser", "new@example.com", "de")
        match = re.search(r"\?activation_key=(\S+)", str(mail.outbox[0].body))
        assert match is not None

        response = self.client.post(
            reverse(
                "django_registration_activate",
                kwargs={"activation_key": match.group(1)},
            ),
            data={"activation_key": match.group(1)},
        )

        assert response.status_code == 302
        user = User.objects.get(username="newuser")
        assert user.is_active
        assert Profile.objects.get(user=user).language == "de"

    def test_register___unsupported_language_keeps_default(self):
        user = User.objects.create_user(username="newuser", email="new@example.com")
        request = RequestFactory().post("/")
        request.LANGUAGE_CODE = "fr"  # type: ignore

        user_registered.send(sender=None, user=user, request=request)

        assert Profile.objects.get(user=user).language == "pl"

    def test_register___duplicate_email_case_insensitive_rejected(self):
        User.objects.create_user(username="old", email="Taken@Example.com")

        response = self.register("newuser", "taken@example.com")

        assert response.status_code == 200
        assert "email" in response.context["form"].errors
        assert not User.objects.filter(username="newuser").exists()
        assert len(mail.outbox) == 0


@override_settings(CACHES=LOCMEM_CACHE)
class ActivationResend(TestCase):
    PATH = "activation_resend"

    def setUp(self):
        cache.clear()

    def test_activation_resend___200_get(self):
        response = self.client.get(reverse(self.PATH))

        assert response.status_code == 200

    def test_activation_resend___invalid_email(self):
        response = self.client.post(reverse(self.PATH), data={"email": "abc"})

        assert response.status_code == 200
        assert "email" in response.context["form"].errors
        assert len(mail.outbox) == 0

    def test_activation_resend___sends_working_activation_link(self):
        user = create_inactive_user("inactive", "Inactive@Example.com")

        response = self.client.post(
            reverse(self.PATH), data={"email": "inactive@example.com"}
        )

        assert response.status_code == 302
        assert getattr(response, "url") == reverse("activation_resend_done")
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ["Inactive@example.com"]
        match = re.search(r"\?activation_key=(\S+)", str(mail.outbox[0].body))
        assert match is not None

        response = self.client.post(
            reverse(
                "django_registration_activate",
                kwargs={"activation_key": match.group(1)},
            ),
            data={"activation_key": match.group(1)},
        )

        assert response.status_code == 302
        user.refresh_from_db()
        assert user.is_active

    def test_activation_resend___no_email_for_unknown_or_active_user(self):
        User.objects.create_user(
            username="active", email="active@example.com", password="x"
        )

        for email in ["active@example.com", "unknown@example.com"]:
            response = self.client.post(reverse(self.PATH), data={"email": email})
            assert response.status_code == 302
            assert getattr(response, "url") == reverse("activation_resend_done")

        assert len(mail.outbox) == 0

    def test_activation_resend___no_email_for_deactivated_user(self):
        user = create_inactive_user("banned", "banned@example.com")
        user.last_login = timezone.now()
        user.save()

        self.client.post(reverse(self.PATH), data={"email": "banned@example.com"})

        assert len(mail.outbox) == 0

    def test_activation_resend___limit_per_email(self):
        create_inactive_user("inactive", "inactive@example.com")

        for _ in range(EMAIL_SEND_LIMIT):
            response = self.client.post(
                reverse(self.PATH), data={"email": "inactive@example.com"}
            )
            assert response.status_code == 302
        response = self.client.post(
            reverse(self.PATH), data={"email": "INACTIVE@example.com"}
        )

        assert response.status_code == 200
        assert response.context["form"].errors["email"] == [EMAIL_SEND_LIMIT_ERROR]
        assert len(mail.outbox) == EMAIL_SEND_LIMIT


@override_settings(CACHES=LOCMEM_CACHE)
class PasswordResetLimit(TestCase):
    def setUp(self):
        cache.clear()

    def test_password_reset___limit_per_email(self):
        User.objects.create_user(
            username="active", email="active@example.com", password="x"
        )

        for _ in range(EMAIL_SEND_LIMIT):
            response = self.client.post(
                reverse("password_reset"), data={"email": "active@example.com"}
            )
            assert response.status_code == 302
            assert getattr(response, "url") == reverse("password_reset_done")
        response = self.client.post(
            reverse("password_reset"), data={"email": "ACTIVE@example.com"}
        )

        assert response.status_code == 200
        assert response.context["form"].errors["email"] == [EMAIL_SEND_LIMIT_ERROR]
        assert len(mail.outbox) == EMAIL_SEND_LIMIT
