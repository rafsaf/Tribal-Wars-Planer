# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from django.contrib.auth.models import User
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django_registration.backends.activation.views import RegistrationView

from base import forms

ACTIVATION_RESEND_COOLDOWN_SECONDS = 600


def activation_resend(request: HttpRequest) -> HttpResponse:
    form = forms.ResendActivationForm(None)
    if request.method == "POST":
        form = forms.ResendActivationForm(request.POST)
        if form.is_valid():
            email: str = form.cleaned_data["email"].lower()
            if cache.add(
                f"activation_resend:{email}", 1, ACTIVATION_RESEND_COOLDOWN_SECONDS
            ):
                # last_login is null only for never activated accounts,
                # admin-deactivated users must stay inactive
                users = User.objects.filter(
                    email__iexact=email, is_active=False, last_login__isnull=True
                )
                registration_view = RegistrationView(request=request)
                for user in users:
                    registration_view.send_activation_email(user)
            return redirect("activation_resend_done")

    return render(
        request, "django_registration/activation_resend_form.html", {"form": form}
    )
