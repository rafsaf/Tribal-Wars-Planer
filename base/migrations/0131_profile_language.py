import datetime

from django.db import migrations, models
from django.db.models import Exists, OuterRef, Subquery

LANGUAGES = ["en", "pl", "hu", "pt-br", "cs", "de"]
# Payment.language was added in 0063 (2022-11-26), older rows got default "en"
PAYMENT_LANGUAGE_SINCE = datetime.date(2022, 11, 27)
CURRENCY_TO_LANGUAGE = {"PLN": "pl", "HUF": "hu", "CZK": "cs", "BRL": "pt-br"}
SERVER_PREFIX_TO_LANGUAGE = {
    "pl": "pl",
    "en": "en",
    "uk": "en",
    "us": "en",
    "hu": "hu",
    "br": "pt-br",
    "pt": "pt-br",
    "cs": "cs",
    "sk": "cs",
    "de": "de",
    "ch": "de",
}


def fill_profile_language(apps, schema_editor):
    Profile = apps.get_model("base", "Profile")
    Payment = apps.get_model("base", "Payment")

    for currency, language in CURRENCY_TO_LANGUAGE.items():
        Payment.objects.filter(
            payment_date__lt=PAYMENT_LANGUAGE_SINCE, language="en", currency=currency
        ).update(language=language)

    for prefix, language in SERVER_PREFIX_TO_LANGUAGE.items():
        Profile.objects.filter(server__prefix=prefix).update(language=language)

    payments = Payment.objects.filter(
        user_id=OuterRef("user_id"),
        language__in=LANGUAGES,
    )
    Profile.objects.filter(Exists(payments)).update(
        language=Subquery(
            payments.order_by("-payment_date", "-pk").values("language")[:1]
        )
    )


class Migration(migrations.Migration):
    dependencies = [
        ("base", "0130_profile_inactivity_warning_sent_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="language",
            field=models.CharField(
                choices=[
                    ("en", "English"),
                    ("pl", "Polish"),
                    ("hu", "Hungarian"),
                    ("pt-br", "Português (Brasil)"),
                    ("cs", "Czech"),
                    ("de", "German"),
                ],
                default="pl",
                max_length=16,
            ),
        ),
        migrations.RunPython(fill_profile_language, migrations.RunPython.noop),
    ]
