import os
import secrets
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
# The launcher creates a persistent local key. Tests can use a temporary one.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(50)
DEBUG = False
ALLOWED_HOSTS = os.getenv(
    "ALLOWED_HOSTS", "localhost,127.0.0.1,[::1],testserver"
).split(",")
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "core",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
ROOT_URLCONF = "core.urls"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
TIME_ZONE = os.getenv("TIME_ZONE", "UTC")
USE_TZ = True
CSRF_FAILURE_VIEW = "core.api.csrf_error"
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 43200
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE / "staywell.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 12},
    }
}
if os.getenv("DB_HOST"):
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["DB_HOST"],
        "NAME": os.getenv("POSTGRES_DB") or "staywell",
        "USER": os.getenv("POSTGRES_USER") or "staywell",
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
    }

# Render terminates TLS at its edge. Use one canonical, trusted origin for printed codes.
RENDER_HOST = os.getenv("RENDER_EXTERNAL_HOSTNAME")
QR_ORIGIN = ""
if RENDER_HOST:
    if not os.getenv("SECRET_KEY") or not os.getenv("DB_HOST"):
        raise RuntimeError(
            "Render needs a persistent SECRET_KEY and PostgreSQL connection."
        )
    ALLOWED_HOSTS = [RENDER_HOST]
    QR_ORIGIN = f"https://{RENDER_HOST}"
    CSRF_TRUSTED_ORIGINS = [QR_ORIGIN]
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
