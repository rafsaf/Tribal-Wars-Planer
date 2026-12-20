# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

import hashlib
import os
import sys
from pathlib import Path
from typing import Any
lazy import logging

from diskcache.fanout import FanoutCache
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.utils.translation import gettext_lazy
from dotenv import load_dotenv
lazy import sentry_sdk
lazy from sentry_sdk.integrations.django import DjangoIntegration
lazy from sentry_sdk.integrations.logging import LoggingIntegration

BASE_DIR = Path(__file__).resolve().parent.parent
BUILD_TAG = os.environ.get("BUILD_TAG", "unknown")

if not load_dotenv(dotenv_path=BASE_DIR / ".env") and "pytest" in sys.modules:
    load_dotenv(dotenv_path=BASE_DIR / "example_env")

PLAUSIBLE_DOMAIN = os.environ.get("PLAUSIBLE_DOMAIN", "")
PLAUSIBLE_SCRIPT_PATH = os.environ.get("PLAUSIBLE_SCRIPT_PATH", "")
PLAUSIBLE_CAPTURE_ON_LOCALHOST = os.environ.get(
    "PLAUSIBLE_CAPTURE_ON_LOCALHOST", "false"
).lower() in {
    "1",
    "true",
    "yes",
    "on",
}

env_debug = os.environ.get("DEBUG", "false")
if env_debug in ["True", "true"]:
    DEBUG = True
else:
    DEBUG = False

TESTING = "pytest" in sys.modules
DEBUG_TOOLBAR = DEBUG and int(os.environ.get("DEBUG_TOOLBAR", "0")) == 1 and not TESTING
MAIN_DOMAIN = os.environ.get("MAIN_DOMAIN", "localhost")
SUB_DOMAIN = os.environ.get("SUB_DOMAIN", "")
ALLOWED_HOSTS = [MAIN_DOMAIN]
if SUB_DOMAIN:
    ALLOWED_HOSTS.append(SUB_DOMAIN)
if "localhost" not in ALLOWED_HOSTS:
    # docker image healthcheck require constantly requesting via localhost
    ALLOWED_HOSTS.append("localhost")
if "127.0.0.1" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("127.0.0.1")

INTERNAL_IPS = [
    "localhost",
    "127.0.0.1",
]

CSRF_TRUSTED_ORIGINS = os.environ.get(
    "CSRF_TRUSTED_ORIGINS", "http://localhost:8000,http://localhost:7999"
).split(",")

SECRET_KEY = os.environ["SECRET_KEY"]

DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL", "example@example.com"
).replace("'", "")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

JOB_MIN_INTERVAL = int(os.environ.get("JOB_MIN_INTERVAL", "10"))
JOB_MAX_INTERVAL = int(os.environ.get("JOB_MAX_INTERVAL", "15"))
WORLD_UPDATE_TRY_COUNT = int(os.environ.get("WORLD_UPDATE_TRY_COUNT", "1"))
WORLD_UPDATE_THREADS = int(os.environ.get("WORLD_UPDATE_THREADS", "1"))
env_world_update_fetch_all = os.environ.get("WORLD_UPDATE_FETCH_ALL", "false")
if env_world_update_fetch_all in ["True", "true"]:
    WORLD_UPDATE_FETCH_ALL = True
else:
    WORLD_UPDATE_FETCH_ALL = False

env_sentry_sdk_active = os.environ.get("SENTRY_SDK_ACTIVE", "false")
if env_sentry_sdk_active in ["True", "true"]:
    SENTRY_SDK_ACTIVE = True
else:
    SENTRY_SDK_ACTIVE = False

if SENTRY_SDK_ACTIVE:
    # keep sentry-sdk 2.x defaults (send_default_pii=False, error logs as events)
    _sentry_denylist = ["forwarded", "-ip", "remote-", "via", "-user"]
    sentry_sdk.init(
        integrations=[
            DjangoIntegration(),
            LoggingIntegration(event_level=logging.ERROR, level=None),
        ],
        dsn=os.environ["SENTRY_DSN"],
        server_name=MAIN_DOMAIN,
        environment=os.environ.get("SENTRY_ENVIRONMENT", "local"),
        release=BUILD_TAG,
        traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        data_collection={
            "user_info": False,
            "http_headers": {
                "request": {"mode": "denylist", "terms": _sentry_denylist}
            },
            "cookies": {"mode": "denylist", "terms": _sentry_denylist},
            "url_query_params": {"mode": "denylist", "terms": _sentry_denylist},
            "database_query_data": False,
            "queues": False,
        },
    )

ADMINS = [DEFAULT_FROM_EMAIL]

INSTALLED_APPS = [
    "tribal_wars_planer",
    "base",
    "rest_api",
    "utils",
    "shipments",
    "crispy_forms",
    "crispy_bootstrap5",
    "django_registration",
    "rest_framework",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_ses",
    "django_otp",
    "django_otp.plugins.otp_static",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_email",
    "otp_yubikey",
    "two_factor",
    "two_factor.plugins.email",
    "two_factor.plugins.yubikey",
    "drf_spectacular",
    "django.contrib.postgres",
]

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication"
    ],
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {"anon": "50/min", "user": "50/min"},
    "NUM_PROXIES": 2,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Tribal Wars Planer API",
    "DESCRIPTION": "Tribal Wars Planer django app, professional tool for creating outlines for off-game coordinators.",
    "VERSION": BUILD_TAG,
    "SERVE_INCLUDE_SCHEMA": False,
    "TAGS": [
        {"name": "public"},
        {"name": "internal"},
    ],
    "EXTERNAL_DOCS": {"url": "https://plemiona-planer.pl/en/documentation/developers/"},
}

LOCALE_PATHS = [os.path.join(BASE_DIR, "locale")]

MIDDLEWARE = [
    "tribal_wars_planer.middlewares.PrometheusBeforeMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "tribal_wars_planer.middlewares.UserDeletedMiddleware",
    "tribal_wars_planer.middlewares.PrometheusAfterMiddleware",
]

if DEBUG_TOOLBAR:
    MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")
    INSTALLED_APPS.append("debug_toolbar")

ROOT_URLCONF = "tribal_wars_planer.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "tribal_wars_planer.context_processors.build_tag",
            ],
        },
    },
]

WSGI_APPLICATION = "tribal_wars_planer.wsgi.application"

STRIPE_PUBLISHABLE_KEY = os.environ.get("STRIPE_PUBLISHABLE_KEY", "")
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_ENDPOINT_SECRET = os.environ.get("STRIPE_ENDPOINT_SECRET", "")

DATABASES: dict[str, dict[str, Any]] = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_NAME", "postgres"),
        "USER": os.environ.get("POSTGRES_USER", "postgres"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
        "HOST": os.environ.get("POSTGRES_HOST", "postgres"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(os.environ.get("CONN_MAX_AGE", "120")),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            # Disable JIT https://www.postgresql.org/docs/current/jit.html
            "options": "-c jit=off",
        },
    }
}

DATABASE_SSL_MODE_ON = os.environ.get("DATABASE_SSL_MODE_ON", "False")
if DATABASE_SSL_MODE_ON in ["True", "true"]:
    DATABASES["default"]["OPTIONS"] = {"sslmode": "require"}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


class PytestPBKDF2PasswordHasher(PBKDF2PasswordHasher):
    """
    A subclass of PBKDF2PasswordHasher that uses 1 iteration.
    """

    iterations = 1


if DEBUG and TESTING:
    PASSWORD_HASHERS = [
        "tribal_wars_planer.settings.PytestPBKDF2PasswordHasher",
    ]

# Internationalization
# https://docs.djangoproject.com/en/3.0/topics/i18n/

LANGUAGE_CODE = "en"
LANGUAGES = [
    ("en", "English"),
    ("pl", "Polish"),
    ("hu", "Hungarian"),
    ("pt-br", "Português (Brasil)"),
    ("cs", "Czech"),
    ("de", "German"),
]
LANGUAGE_TO_CURRENCY = {
    "en": "EUR",  # EUR
    "pl": "PLN",  # Polish Złoty
    "hu": "HUF",  # Hungarian Forint
    "pt-br": "BRL",  # Brazilian Real
    "cs": "CZK",  # Czech Koruna
    "de": "EUR",
}

LANGUAGE_COOKIE_AGE = 31104000
DATA_UPLOAD_MAX_MEMORY_SIZE = 40107200
TIME_ZONE = "Europe/Warsaw"

USE_I18N = True

USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/3.0/howto/static-files/
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage",
    },
}
STATIC_URL = "/static/"
STATIC_ROOT = os.path.join(BASE_DIR, "static")

MEDIA_URL = "/media/"
MEDIA_ROOT = os.path.join(BASE_DIR, "media")

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

LOGIN_REDIRECT_URL = "base:base"
LOGIN_URL = "two_factor:login"
LOGOUT_REDIRECT_URL = "base:base"

EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY", "")
AWS_SES_REGION_NAME = os.environ.get("AWS_SES_REGION_NAME", "")
AWS_SES_REGION_ENDPOINT = os.environ.get("AWS_SES_REGION_ENDPOINT", "")
AWS_SES_CONFIGURATION_SET = os.environ.get("AWS_SES_CONFIGURATION_SET") or None
# SES events webhook is enabled only when trusted SNS topics are set
AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS = [
    arn
    for arn in os.environ.get("AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS", "").split(",")
    if arn
]
# record permanent bounces and complaints in admin "Blacklisted emails",
# sending is still not blocked by it (AWS_SES_USE_BLACKLIST)
AWS_SES_ADD_BOUNCE_TO_BLACKLIST = True
AWS_SES_ADD_COMPLAINT_TO_BLACKLIST = True
INPUT_OUTLINE_MAX_TARGETS = int(os.environ.get("INPUT_OUTLINE_MAX_TARGETS", "10000"))

TRIBALWARS_ANDROID_APP_NAME = "air.com.innogames.staemme"
METRICS_EXPORT_ENDPOINT_SECRET = os.environ.get(
    "METRICS_EXPORT_ENDPOINT_SECRET", "secret"
)

env_premium_acount_validation_on = os.environ.get(
    "PREMIUM_ACCOUNT_VALIDATION_ON", "false"
)
if env_premium_acount_validation_on in ["True", "true"]:
    PREMIUM_ACCOUNT_VALIDATION_ON = True
else:
    PREMIUM_ACCOUNT_VALIDATION_ON = False

PREMIUM_ACCOUNT_MAX_TARGETS_FREE = int(
    os.environ.get("PREMIUM_ACCOUNT_MAX_TARGETS_FREE", "25")
)
ACCOUNT_PERMANENT_REMOVAL_DAYS = int(
    os.environ.get("ACCOUNT_PERMANENT_REMOVAL_DAYS", "7")
)
INACTIVE_ACCOUNT_AFTER_DAYS = int(os.environ.get("INACTIVE_ACCOUNT_AFTER_DAYS", "730"))
INACTIVE_ACCOUNT_REMOVAL_DAYS = int(
    os.environ.get("INACTIVE_ACCOUNT_REMOVAL_DAYS", "7")
)
INACTIVE_ACCOUNT_MAX_EMAILS_PER_DAY = int(
    os.environ.get("INACTIVE_ACCOUNT_MAX_EMAILS_PER_DAY", "100")
)

TRIBAL_WARS_SUPPORTED_SERVERS = [
    ("plemiona.pl", "pl", "Europe/Warsaw"),
    ("tribalwars.net", "en", "Europe/London"),
    ("die-staemme.de", "de", "Europe/Berlin"),
    ("staemme.ch", "ch", "Europe/Zurich"),
    ("tribalwars.nl", "nl", "Europe/Amsterdam"),
    ("tribalwars.com.br", "br", "America/Sao_Paulo"),
    ("tribalwars.com.pt", "pt", "Europe/Lisbon"),
    ("divokekmeny.cz", "cs", "Europe/Prague"),
    ("triburile.ro", "ro", "Europe/Bucharest"),
    ("voynaplemyon.com", "ru", "Europe/Moscow"),
    ("fyletikesmaxes.gr", "gr", "Europe/Athens"),
    ("divoke-kmene.sk", "sk", "Europe/Bratislava"),
    ("klanhaboru.hu", "hu", "Europe/Budapest"),
    ("tribals.it", "it", "Europe/Rome"),
    ("klanlar.org", "tr", "Europe/Istanbul"),
    ("guerretribale.fr", "fr", "Europe/Paris"),
    ("guerrastribales.es", "es", "Europe/Madrid"),
    ("tribalwars.ae", "ae", "Asia/Dubai"),
    ("tribalwars.co.uk", "uk", "Europe/London"),
    ("tribalwars.us", "us", "America/New_York"),
]

SUPPORTED_CURRENCIES = [
    "PLN",
    "EUR",
    "HUF",
    "BRL",
    "CZK",
]
ZERO_DECIMAL_CURRENCIES = {
    "BIF",
    "CLP",
    "DJF",
    "GNF",
    "JPY",
    "KMF",
    "KRW",
    "PYG",
    "RWF",
    "UGX",
    "VND",
    "VUV",
    "XAF",
    "XOF",
    "XPF",
}
DEFAULT_CURRENCY = "PLN"
STRIPE_VERSION = "2026-02-25.clover"

SUPPORTED_CURRENCIES_CHOICES = [
    (currency, currency) for currency in SUPPORTED_CURRENCIES
]

ACCOUNT_ACTIVATION_DAYS = 1
env_registration_open = os.environ.get("REGISTRATION_OPEN", "true")
if env_registration_open in ["False", "false"]:
    REGISTRATION_OPEN = False
else:
    REGISTRATION_OPEN = True

env_altcha_enabled = os.environ.get("ALTCHA_ENABLED", "true")
ALTCHA_ENABLED = env_altcha_enabled not in ["False", "false"] and not TESTING
ALTCHA_HMAC_SECRET = hashlib.sha256(f"altcha:{SECRET_KEY}".encode()).hexdigest()
# scrypt: cost is N, memory per attempt is 128 * N * r bytes (r=8)
ALTCHA_ALGORITHM = "SCRYPT"
ALTCHA_COST = int(os.environ.get("ALTCHA_COST", "2048"))
ALTCHA_SCRYPT_BLOCK_SIZE = 8
ALTCHA_EXPIRE_SECONDS = 20 * 60

YUBICO_VALIDATION_SERVICE_API_ID = int(
    os.environ.get("YUBICO_VALIDATION_SERVICE_API_ID", "0")
)
YUBICO_VALIDATION_SERVICE_API_KEY = os.environ.get(
    "YUBICO_VALIDATION_SERVICE_API_KEY", ""
)

DJANGO_LOG_LEVEL = os.environ.get("DJANGO_LOG_LEVEL", "INFO")
DJANGO_LOG_HANDLERS = ["error", "info", "warning", "debug"]
if DJANGO_LOG_LEVEL == "DEBUG":
    DJANGO_LOG_HANDLERS.append("debug_stream")

# Create directories, handling read-only filesystem gracefully
for dir_name in [
    "logs",
    "prometheus_multi_proc_dir",
    "media",
    "disk_cache",
    "default_disk_cache",
]:
    try:
        os.makedirs(dir_name, exist_ok=True)
    except OSError, PermissionError:
        # In read-only environments (like rootless containers with read_only: true),
        # directories should be mounted as volumes or tmpfs
        pass

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} [{levelname}] {name}: {message}",
            "style": "{",
        },
        "simple": {
            "format": "{asctime}|{message}",
            "style": "{",
        },
    },
    "handlers": {
        "debug_stream": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
            "level": "DEBUG",
        },
        "error": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs/django_error.log",
            "formatter": "verbose",
            "level": "ERROR",
        },
        "warning": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs/django_warning.log",
            "formatter": "verbose",
            "level": "WARNING",
        },
        "info": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs/django_info.log",
            "formatter": "verbose",
            "level": "INFO",
        },
        "debug": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs/django_debug.log",
            "formatter": "verbose",
            "level": "DEBUG",
        },
    },
    "loggers": {
        "": {
            "level": DJANGO_LOG_LEVEL,
            "handlers": DJANGO_LOG_HANDLERS,
            "propagate": False,
        },
    },
}

# disk cache im temp dir, 20gb limit
fanout_cache = FanoutCache(
    directory=BASE_DIR / "disk_cache", shards=20, timeout=1, size_limit=20 * 2**30
)

if TESTING:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.dummy.DummyCache",
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "diskcache.DjangoCache",
            "LOCATION": str(BASE_DIR / "default_disk_cache"),
            "TIMEOUT": 300,
            # ^-- Django setting for default timeout of each key.
            "SHARDS": 8,
            "DATABASE_TIMEOUT": 0.010,  # 10 milliseconds
            # ^-- Timeout for each DjangoCache database transaction.
            "OPTIONS": {"size_limit": 2 * 2**30},  # 2 gigabyte
        },
    }

OTP_EMAIL_BODY_TEMPLATE_PATH = "otp_email_body_template.txt"
OTP_EMAIL_BODY_HTML_TEMPLATE_PATH = "otp_email_body_template.html"
OTP_EMAIL_SUBJECT = gettext_lazy("Your Plemiona Planer Login Code")
