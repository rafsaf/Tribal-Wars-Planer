# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from django.contrib import admin
from django.contrib.auth.models import User
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from base.admin import AdminUser
from base.models import Profile
from base.tests.test_utils.create_user import create_user


def _admin_request(path: str):
    superuser = create_user("superuser", "pass", is_superuser=True)
    User.objects.filter(pk=superuser.pk).update(is_staff=True)
    request = RequestFactory().get(path)
    request.user = User.objects.get(pk=superuser.pk)
    request.user.is_verified = lambda: True  # type: ignore
    return request


def test_admin_user___registered_custom_admin() -> None:
    assert isinstance(admin.site._registry[User], AdminUser)


def test_admin_user___changelist_shows_profile_data() -> None:
    user = create_user("player", "pass")
    Profile.objects.filter(user=user).update(
        language="de", inactivity_warning_sent_at=timezone.now()
    )
    request = _admin_request(reverse("admin:auth_user_changelist"))

    response = admin.site._registry[User].changelist_view(request)
    response.render()  # type: ignore

    assert response.status_code == 200
    content = response.content.decode()
    assert "player" in content
    assert reverse("admin:base_profile_change", args=[user.profile.pk]) in content  # type: ignore
    assert 'class="field-profile__language">German<' in content


def test_admin_user___change_view_works() -> None:
    user = create_user("player", "pass")
    request = _admin_request(reverse("admin:auth_user_change", args=[user.pk]))

    response = admin.site._registry[User].change_view(request, str(user.pk))
    response.render()  # type: ignore

    assert response.status_code == 200
