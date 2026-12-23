"""Minimal Django settings for the payments demo front-end.

No database models, no admin, no auth: this app is a thin, honest
server-rendered front-end (Django templates + HTMX) over the existing
payments-grpc-lab HTTP API. The API remains the source of truth.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "demo-only-not-a-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "demo",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.csrf",
            ],
        },
    },
]

# Django requires a database setting even though this demo stores nothing.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# The payments-grpc-lab FastAPI edge (docker compose stack).
PAYMENTS_API_URL = os.environ.get("PAYMENTS_API_URL", "http://localhost:8080")

# The API has no "list accounts" endpoint, so the bank screen watches
# these known demo accounts.
DEMO_ACCOUNTS = ["alice", "bob"]

# Where the payments-grpc-lab repo lives, for the Tests screen's
# "run the suite" button. Defaults to a sibling folder of this demo
# (…\narditech\payments-grpc-lab next to …\narditech\payments-django-demo);
# override with the PAYMENTS_REPO_PATH environment variable.
PAYMENTS_REPO_PATH = os.environ.get(
    "PAYMENTS_REPO_PATH", str(BASE_DIR.parent / "payments-grpc-lab")
)
