# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import re

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core import mail, signing
from django.urls import reverse
from django.utils import translation
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django_otp.plugins.otp_totp.models import TOTPDevice
from django_registration.backends.activation import REGISTRATION_SALT
from parameterized import parameterized

from base.tests.test_utils.mini_setup import MiniSetup

FOCUS_TEMPLATE = "two_factor/_base_focus.html"
AUTH_CARD = b"auth-card"
LOGIN_FOOTER = b'<div class="auth-footer">'

ANONYMOUS_PAGES = [
    "two_factor:login",
    "django_registration_register",
    "django_registration_complete",
    "django_registration_disallowed",
    "django_registration_activation_complete",
    "activation_resend",
    "activation_resend_done",
    "password_reset",
    "password_reset_done",
    "password_reset_complete",
]
LOGGED_IN_PAGES = [
    "password_change",
    "password_change_done",
    "two_factor:setup",
]
LANGUAGE_CODES = [code for code, _ in settings.LANGUAGES]


def activation_key(user: User) -> str:
    return signing.dumps(obj=user.get_username(), salt=REGISTRATION_SALT)


class ShortFormPages(MiniSetup):
    def get(self, name: str, language: str = "en", **kwargs):
        with translation.override(language):
            url = reverse(name, kwargs=kwargs or None)
        return self.client.get(url, follow=True)

    def assert_card(self, response) -> None:
        assert response.status_code == 200
        self.assertTemplateUsed(response, FOCUS_TEMPLATE)
        assert AUTH_CARD in response.content

    @parameterized.expand(
        [(name, lang) for name in ANONYMOUS_PAGES for lang in LANGUAGE_CODES]
    )
    def test_anonymous_page___renders_card(self, name: str, language: str):
        self.assert_card(self.get(name, language))

    @parameterized.expand(
        [(name, lang) for name in LOGGED_IN_PAGES for lang in LANGUAGE_CODES]
    )
    def test_logged_in_page___renders_card(self, name: str, language: str):
        self.login_me()

        self.assert_card(self.get(name, language))

    def test_login___auth_step_has_footer_links(self):
        response = self.get("two_factor:login")

        self.assert_card(response)
        assert LOGIN_FOOTER in response.content
        for name in [
            "django_registration_register",
            "password_reset",
            "activation_resend",
        ]:
            assert f'href="{reverse(name)}"'.encode() in response.content

    def test_login___token_step_has_no_footer_links(self):
        TOTPDevice.objects.create(user=self.me(), name="default", confirmed=True)

        response = self.client.post(
            reverse("two_factor:login"),
            {
                "login_view-current_step": "auth",
                "auth-username": self.username,
                "auth-password": self.password,
            },
        )

        assert response.context["wizard"]["steps"].current == "token"
        self.assert_card(response)
        assert LOGIN_FOOTER not in response.content

    def test_login___submit_buttons_not_hidden_when_disabled(self):
        response = self.get("two_factor:login")

        assert b"button.btn:disabled {" not in response.content
        assert b'button.btn[type="button"]:disabled {' in response.content

    def test_activation___get_with_key_renders_hidden_key_and_button(self):
        user = User.objects.create_user(username="inactive", is_active=False)
        key = activation_key(user)

        response = self.client.get(
            reverse("django_registration_activate", kwargs={"activation_key": key})
            + f"?activation_key={key}"
        )

        self.assert_card(response)
        assert f'type="hidden" name="activation_key" value="{key}"'.encode() in (
            response.content
        )
        assert b'type="text" name="activation_key"' not in response.content
        assert b"Activation failed!" not in response.content

    def test_activation___get_without_key_renders_visible_field(self):
        response = self.client.get(
            reverse("django_registration_activate", kwargs={"activation_key": "x"})
        )

        self.assert_card(response)
        assert b'type="text" name="activation_key"' in response.content

    def test_activation___invalid_key_renders_error_card(self):
        response = self.client.post(
            reverse("django_registration_activate", kwargs={"activation_key": "x"}),
            data={"activation_key": "invalid"},
        )

        self.assert_card(response)
        assert b"Activation failed!" in response.content
        assert b"auth-icon-danger" in response.content
        assert f'href="{reverse("activation_resend")}"'.encode() in response.content
        assert b'name="activation_key"' not in response.content

    def test_activation___already_active_renders_error_code(self):
        key = activation_key(self.me())

        response = self.client.post(
            reverse("django_registration_activate", kwargs={"activation_key": key}),
            data={"activation_key": key},
        )

        self.assert_card(response)
        assert b"Activation failed!" in response.content
        assert b"already_activated" in response.content

    def test_registration___full_flow_renders_every_page(self):
        response = self.get("django_registration_register")
        self.assert_card(response)

        response = self.client.post(
            reverse("django_registration_register"),
            data={
                "username": "newuser",
                "email": "new@example.com",
                "password1": "S0me-strong-passw0rd!",
                "password2": "S0me-strong-passw0rd!",
            },
            follow=True,
        )
        self.assert_card(response)
        self.assertTemplateUsed(
            response, "django_registration/registration_complete.html"
        )

        match = re.search(r"\S+\?activation_key=\S+", str(mail.outbox[0].body))
        assert match is not None
        response = self.client.get(match.group(0))
        self.assert_card(response)
        hidden = re.search(
            rb'type="hidden" name="activation_key" value="([^"]+)"', response.content
        )
        assert hidden is not None

        response = self.client.post(
            match.group(0).split("?")[0],
            data={"activation_key": hidden.group(1).decode()},
            follow=True,
        )
        self.assert_card(response)
        self.assertTemplateUsed(
            response, "django_registration/activation_complete.html"
        )
        assert User.objects.get(username="newuser").is_active

    def test_password_reset_confirm___invalid_link_renders_error_card(self):
        response = self.get(
            "password_reset_confirm", uidb64="abc", token="invalid-token"
        )

        self.assert_card(response)
        assert not response.context["validlink"]
        assert b"auth-icon-danger" in response.content
        assert f'href="{reverse("password_reset")}"'.encode() in response.content

    def test_password_reset_confirm___valid_link_sets_password(self):
        user = self.me()
        uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        response = self.get("password_reset_confirm", uidb64=uidb64, token=token)
        self.assert_card(response)
        assert response.context["validlink"]
        assert b'name="new_password1"' in response.content

        response = self.client.post(
            response.redirect_chain[-1][0],
            data={
                "new_password1": "N3w-strong-passw0rd!",
                "new_password2": "N3w-strong-passw0rd!",
            },
            follow=True,
        )
        self.assert_card(response)
        self.assertTemplateUsed(response, "registration/password_reset_complete.html")
        user.refresh_from_db()
        assert user.check_password("N3w-strong-passw0rd!")

    def test_password_change___full_flow(self):
        self.login_me()

        response = self.client.post(
            reverse("password_change"),
            data={
                "old_password": self.password,
                "new_password1": "N3w-strong-passw0rd!",
                "new_password2": "N3w-strong-passw0rd!",
            },
            follow=True,
        )

        self.assert_card(response)
        self.assertTemplateUsed(response, "registration/password_change_done.html")
