# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from django.urls import reverse

from base.models import Profile
from base.tests.test_utils.mini_setup import MiniSetup


class SetLanguage(MiniSetup):
    def test_set_language___not_auth_works(self):
        response = self.client.post(
            reverse("set_language"), data={"language": "de", "next": "/"}
        )
        assert response.status_code == 302

    def test_set_language___updates_profile_language(self):
        self.login_me()
        response = self.client.post(
            reverse("set_language"), data={"language": "de", "next": "/"}
        )
        assert response.status_code == 302
        assert Profile.objects.get(user=self.me()).language == "de"

    def test_set_language___invalid_language_ignored(self):
        self.login_me()
        self.client.post(reverse("set_language"), data={"language": "xx", "next": "/"})
        self.client.post(reverse("set_language"), data={"language": "fr", "next": "/"})
        assert Profile.objects.get(user=self.me()).language == "pl"
