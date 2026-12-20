# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

"""tribal_wars_planer URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views
from django.urls import include, path
from django.views.generic.base import TemplateView
from django_registration.backends.activation.views import (
    ActivationView,
    RegistrationView,
)
from django_ses.views import SESEventWebhookView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from two_factor.forms import AuthenticationTokenForm, BackupTokenForm
from two_factor.urls import urlpatterns as tf_urls
from two_factor.views import LoginView

from base.forms import (
    AltchaAuthenticationForm,
    AltchaRegistrationForm,
    LimitedPasswordResetForm,
)
from base.views.altcha import altcha_challenge
from base.views.analytics import plausible_config_script, plausible_proxy_script
from base.views.profile import set_language
from base.views.registration import activation_resend

urlpatterns = [
    path("api/", include("rest_api.urls")),
    path(
        "api/public/analytics/plausible/config.js",
        plausible_config_script,
        name="public_plausible_config_script",
    ),
    path(
        "api/public/analytics/plausible/script.js",
        plausible_proxy_script,
        name="public_plausible_proxy_script",
    ),
    path(
        "api/public/altcha/challenge/",
        altcha_challenge,
        name="public_altcha_challenge",
    ),
    path("api/public/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/public/schema/swagger-ui/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/public/schema/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]

if settings.AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS:
    urlpatterns.append(
        path(
            "api/ses-webhook/",
            SESEventWebhookView.as_view(),
            name="ses_event_webhook",
        )
    )

urlpatterns += i18n_patterns(  # type: ignore
    path("admin/", admin.site.urls),
    path("", include("base.urls")),
    path("shipments/", include("shipments.urls")),
    path(
        "",
        include(
            (
                [
                    path(
                        "account/login/",
                        LoginView.as_view(
                            form_list=(
                                (LoginView.AUTH_STEP, AltchaAuthenticationForm),
                                (LoginView.TOKEN_STEP, AuthenticationTokenForm),
                                (LoginView.BACKUP_STEP, BackupTokenForm),
                            )
                        ),
                        name="login",
                    ),
                    *tf_urls[0],
                ],
                tf_urls[1],
            )
        ),
    ),
    path("i18n/setlang/", set_language, name="set_language"),
    path(
        "activate/complete/",
        TemplateView.as_view(
            template_name="django_registration/activation_complete.html"
        ),
        name="django_registration_activation_complete",
    ),
    path("activate/resend/", activation_resend, name="activation_resend"),
    path(
        "activate/resend/done/",
        TemplateView.as_view(
            template_name="django_registration/activation_resend_done.html"
        ),
        name="activation_resend_done",
    ),
    path(
        "activate/<str:activation_key>/",
        ActivationView.as_view(),
        name="django_registration_activate",
    ),
    path(
        "register/",
        RegistrationView.as_view(form_class=AltchaRegistrationForm),
        name="django_registration_register",
    ),
    path(
        "register/complete/",
        TemplateView.as_view(
            template_name="django_registration/registration_complete.html"
        ),
        name="django_registration_complete",
    ),
    path(
        "register/disallowed/",
        TemplateView.as_view(
            template_name="django_registration/registration_disallowed.html"
        ),
        name="django_registration_disallowed",
    ),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path(
        "password_change/", views.PasswordChangeView.as_view(), name="password_change"
    ),
    path(
        "password_change/done/",
        views.PasswordChangeDoneView.as_view(),
        name="password_change_done",
    ),
    path(
        "password_reset/",
        views.PasswordResetView.as_view(form_class=LimitedPasswordResetForm),
        name="password_reset",
    ),
    path(
        "password_reset/done/",
        views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)  # type: ignore
if settings.DEBUG_TOOLBAR:
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += debug_toolbar_urls()
