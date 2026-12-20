# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import datetime
import logging
from typing import Any

import altcha
from django import forms
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy

log = logging.getLogger(__name__)

ALTCHA_FIELD_NAME = "altcha"
# updated by `make altcha_update`
ALTCHA_WIDGET_VERSION = "3.9.1"
ALTCHA_WIDGET_INTEGRITY = (
    "sha384-O6+8DuRMnHMc5QTSj85bUF2E0k4U0JDMSzWJ5UEdUjVuxHiBMGLt87oTI31Nb1l4"
)


def create_altcha_challenge() -> dict[str, Any]:
    challenge = altcha.create_challenge(
        algorithm=settings.ALTCHA_ALGORITHM,
        cost=settings.ALTCHA_COST,
        memory_cost=settings.ALTCHA_SCRYPT_BLOCK_SIZE,
        parallelism=1,
        expires_at=timezone.now()
        + datetime.timedelta(seconds=settings.ALTCHA_EXPIRE_SECONDS),
        hmac_secret=settings.ALTCHA_HMAC_SECRET,
    )
    return challenge.to_dict()


def verify_altcha_payload(payload: str) -> bool:
    try:
        parsed = altcha.Payload.from_base64(payload)
    except Exception:
        return False

    result = altcha.verify_solution(parsed, settings.ALTCHA_HMAC_SECRET)
    if not result.verified:
        return False

    # signed challenge nonce is unique, reject reused solutions
    used_key = f"altcha_used:{parsed.challenge.parameters.nonce}"
    if not cache.add(used_key, 1, settings.ALTCHA_EXPIRE_SECONDS):
        log.info("altcha payload reused")
        return False
    return True


class AltchaWidget(forms.Widget):
    template_name = "base/widgets/altcha.html"

    def get_context(self, name: str, value: Any, attrs: dict | None) -> dict:
        context = super().get_context(name, None, attrs)
        context["widget"].update(
            {
                "enabled": settings.ALTCHA_ENABLED,
                "challenge_url": reverse("public_altcha_challenge"),
                "version": ALTCHA_WIDGET_VERSION,
                "integrity": ALTCHA_WIDGET_INTEGRITY,
                "scrypt_worker_url": static(
                    f"altcha/{ALTCHA_WIDGET_VERSION}/scrypt.js"
                ),
                "is_invalid": "is-invalid"
                in str(context["widget"]["attrs"].get("class", "")),
            }
        )
        return context


class AltchaField(forms.CharField):
    widget = AltchaWidget
    default_error_messages = {
        "required": gettext_lazy("Please complete the verification."),
        "invalid": gettext_lazy("Verification failed, please try again."),
    }

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("label", "")
        super().__init__(**kwargs)

    def validate(self, value: str) -> None:
        if not settings.ALTCHA_ENABLED:
            return
        super().validate(value)
        if not verify_altcha_payload(value):
            raise ValidationError(self.error_messages["invalid"], code="invalid")


class AltchaFormMixin(forms.Form):
    altcha = AltchaField()

    def clean(self) -> dict[str, Any] | None:
        # skip other checks (e.g. authenticate) for unverified requests
        if ALTCHA_FIELD_NAME in self.errors:
            return self.cleaned_data
        return super().clean()
