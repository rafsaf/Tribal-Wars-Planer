# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from pathlib import Path

import two_factor
from django.conf import settings
from django.urls import reverse
from django_otp.plugins.otp_totp.models import TOTPDevice
from parameterized import parameterized

from base.tests.test_utils.mini_setup import MiniSetup

UPSTREAM_DIR = Path(two_factor.__file__).parent / "templates"
OVERRIDE_DIR = Path(settings.BASE_DIR) / "templates"

# upstream class -> our class, everything else must stay identical to upstream
CLASS_CHANGES = {
    "two_factor/_wizard_actions.html": [
        ('class="float-right btn btn-link"', 'class="btn btn-outline-ocean me-2"'),
        ('class="btn btn-secondary"', 'class="btn btn-secondary me-2"'),
        ('class="btn btn-primary"', 'class="btn btn-ocean"'),
    ],
    "two_factor/_base_focus.html": [
        ('class="container"', 'class="container auth-page"'),
        ('class="row"', 'class="row justify-content-center"'),
        (
            'class="col-md-5 offset-md-3"',
            'class="col-md-8 col-lg-6 col-xl-5 auth-card"',
        ),
    ],
}

NEXT_BUTTON = b'<button type="submit" class="btn btn-ocean">'
BACK_BUTTON = b'class="btn btn-secondary me-2"'
CENTERED_COLUMN = b'<div class="col-md-8 col-lg-6 col-xl-5 auth-card">'


class TemplateOverrides(MiniSetup):
    def assert_overrides_used(self, response) -> None:
        for template in CLASS_CHANGES:
            origins = [
                t.origin.name
                for t in response.templates
                if t.origin.template_name == template
            ]
            assert origins == [str(OVERRIDE_DIR / template)], template
        assert NEXT_BUTTON in response.content
        assert CENTERED_COLUMN in response.content
        assert b"btn-primary" not in response.content
        assert b"offset-md-3" not in response.content

    @parameterized.expand(list(CLASS_CHANGES.items()))
    def test_override___matches_upstream_template_except_classes(
        self, template: str, class_changes: list[tuple[str, str]]
    ):
        upstream = (UPSTREAM_DIR / template).read_text()
        for old, new in class_changes:
            assert upstream.count(old) == 1, f"upstream changed, update override: {old}"
            upstream = upstream.replace(old, new)

        assert (OVERRIDE_DIR / template).read_text() == upstream

    def test_login___auth_step(self):
        response = self.client.get(reverse("two_factor:login"))

        assert response.status_code == 200
        self.assert_overrides_used(response)
        assert b'class="btn btn-outline-ocean me-2"' in response.content
        assert BACK_BUTTON not in response.content

    def test_login___token_step_has_back_button(self):
        TOTPDevice.objects.create(user=self.me(), name="default", confirmed=True)

        response = self.client.post(
            reverse("two_factor:login"),
            {
                "login_view-current_step": "auth",
                "auth-username": self.username,
                "auth-password": self.password,
            },
        )

        assert response.status_code == 200
        assert response.context["wizard"]["steps"].current == "token"
        self.assert_overrides_used(response)
        assert BACK_BUTTON in response.content

    def test_setup___welcome_step(self):
        self.login_me()

        response = self.client.get(reverse("two_factor:setup"))

        assert response.status_code == 200
        self.assert_overrides_used(response)
        assert BACK_BUTTON not in response.content

    def test_setup___method_step_has_back_button(self):
        self.login_me()

        response = self.client.post(
            reverse("two_factor:setup"), {"setup_view-current_step": "welcome"}
        )

        assert response.status_code == 200
        assert response.context["wizard"]["steps"].current == "method"
        self.assert_overrides_used(response)
        assert BACK_BUTTON in response.content
