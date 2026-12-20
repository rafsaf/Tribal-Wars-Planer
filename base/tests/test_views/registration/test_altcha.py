# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import time

import altcha
from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse

from base.altcha import (
    ALTCHA_WIDGET_VERSION,
    AltchaField,
    create_altcha_challenge,
    verify_altcha_payload,
)
from base.tests.test_utils.mini_setup import MiniSetup

LOCMEM_CACHE = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
REQUIRED_ERROR = AltchaField.default_error_messages["required"]
INVALID_ERROR = AltchaField.default_error_messages["invalid"]


def solved_payload() -> str:
    challenge = altcha.Challenge.from_dict(create_altcha_challenge())
    solution = altcha.solve_challenge(challenge)
    assert solution is not None
    return altcha.Payload(challenge, solution).to_base64()


@override_settings(ALTCHA_ENABLED=True, ALTCHA_COST=16, CACHES=LOCMEM_CACHE)
class Altcha(MiniSetup):
    def setUp(self):
        super().setUp()
        cache.clear()

    def test_altcha_challenge___200_signed_no_cache(self):
        response = self.client.get(reverse("public_altcha_challenge"))

        assert response.status_code == 200
        assert "no-cache" in response["Cache-Control"]
        data = response.json()
        assert data["parameters"]["algorithm"] == "SCRYPT"
        assert data["parameters"]["expiresAt"] > time.time()
        assert data["signature"]

    def test_widget___registers_scrypt_worker(self):
        response = self.client.get(reverse("password_reset"))

        assert response.status_code == 200
        assert b'$altcha.algorithms.set("SCRYPT"' in response.content
        assert (
            f"/static/altcha/{ALTCHA_WIDGET_VERSION}/scrypt.".encode()
            in response.content
        )
        assert b'<altcha-widget name="altcha"' in response.content

    def test_altcha_challenge___405_post(self):
        response = self.client.post(reverse("public_altcha_challenge"))

        assert response.status_code == 405

    def test_verify___valid_payload_once(self):
        payload = solved_payload()

        assert verify_altcha_payload(payload)
        assert not verify_altcha_payload(payload)

    def test_verify___invalid_payloads(self):
        challenge = altcha.Challenge.from_dict(create_altcha_challenge())
        solution = altcha.solve_challenge(challenge)
        assert solution is not None
        challenge.parameters.cost = 32
        tampered = altcha.Payload(challenge, solution).to_base64()

        for payload in ["", "abc", "e30=", tampered]:
            assert not verify_altcha_payload(payload)

    def test_verify___expired_payload(self):
        payload = solved_payload()

        with override_settings(ALTCHA_EXPIRE_SECONDS=-1):
            assert not verify_altcha_payload(solved_payload())
        assert verify_altcha_payload(payload)

    def test_password_reset___requires_altcha_and_does_not_burn_limit(self):
        self.me()
        email = self.me().email

        response = self.client.post(reverse("password_reset"), data={"email": email})

        assert response.status_code == 200
        assert response.context["form"].errors == {"altcha": [REQUIRED_ERROR]}
        assert len(mail.outbox) == 0
        assert cache.get(f"email_send_limit:password_reset:{email.lower()}") is None

        response = self.client.post(
            reverse("password_reset"), data={"email": email, "altcha": "abc"}
        )
        assert response.context["form"].errors == {"altcha": [INVALID_ERROR]}

        response = self.client.post(
            reverse("password_reset"),
            data={"email": email, "altcha": solved_payload()},
        )
        assert response.status_code == 302
        assert len(mail.outbox) == 1

    def test_activation_resend___requires_altcha(self):
        response = self.client.post(
            reverse("activation_resend"), data={"email": "x@example.com"}
        )

        assert response.status_code == 200
        assert response.context["form"].errors == {"altcha": [REQUIRED_ERROR]}

        response = self.client.post(
            reverse("activation_resend"),
            data={"email": "x@example.com", "altcha": solved_payload()},
        )
        assert response.status_code == 302

    def test_register___requires_altcha(self):
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password1": "S0me-strong-passw0rd!",
            "password2": "S0me-strong-passw0rd!",
        }

        response = self.client.post(reverse("django_registration_register"), data)

        assert response.status_code == 200
        assert response.context["form"].errors == {"altcha": [REQUIRED_ERROR]}
        assert not User.objects.filter(username="newuser").exists()

        response = self.client.post(
            reverse("django_registration_register"),
            data | {"altcha": solved_payload()},
        )
        assert response.status_code == 302
        assert len(mail.outbox) == 1

    def login_post(self, password: str, payload: str | None):
        data = {
            "login_view-current_step": "auth",
            "auth-username": self.username,
            "auth-password": password,
        }
        if payload is not None:
            data["auth-altcha"] = payload
        return self.client.post(reverse("two_factor:login"), data)

    def test_login___requires_altcha_without_leaking_password_check(self):
        self.me()

        for password in [self.password, "wrong"]:
            response = self.login_post(password, None)
            assert response.status_code == 200
            assert response.context["form"].errors == {"altcha": [REQUIRED_ERROR]}
            assert "_auth_user_id" not in self.client.session

        response = self.login_post("wrong", solved_payload())
        assert response.status_code == 200
        assert "altcha" not in response.context["form"].errors
        assert response.context["form"].errors["__all__"]

        response = self.login_post(self.password, solved_payload())
        assert response.status_code == 302
        assert self.client.session["_auth_user_id"] == str(self.me().pk)
