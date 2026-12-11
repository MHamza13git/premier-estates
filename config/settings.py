"""
Django settings for the Premier Estates project.

Every secret and environment-specific value is read from environment
variables (or a local, git-ignored .env file). Nothing sensitive is
hardcoded here. See .env.example for the full list of variables.
"""
import os
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
    SECURE_SSL_REDIRECT=(bool, False),
    EMAIL_PORT=(int, 587),
    EMAIL_USE_TLS=(bool, True),
    INQUIRY_RATE_LIMIT=(int, 5),
    INQUIRY_RATE_WINDOW=(int, 3600),
    SERVE_MEDIA=(bool, False),
)

# Read a local env file if present (git-ignored). ENV_FILE lets you point
# management commands at another file, e.g. ENV_FILE=.env.vercel
environ.Env.read_env(BASE_DIR / os.environ.get("ENV_FILE", ".env"))

# Vercel sets VERCEL=1 at build and run time.
ON_VERCEL = bool(os.environ.get("VERCEL"))

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
SECRET_KEY = env("SECRET_KEY")  # required, no default on purpose
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.sitemaps",
    "listings",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "listings.context_processors.site_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# Database: SQLite by default, PostgreSQL via DATABASE_URL
#   e.g. postgres://USER:PASSWORD@HOST:5432/DBNAME
# ---------------------------------------------------------------------------
DATABASES = {
    "default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")
}
if DATABASES["default"]["ENGINE"].endswith("postgresql"):
    # Serverless-friendly settings for a connection pooler (e.g. Supabase
    # transaction pooler, port 6543): no long-lived connections, no
    # server-side cursors and no prepared statements.
    DATABASES["default"]["CONN_MAX_AGE"] = 0
    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
    DATABASES["default"].setdefault("OPTIONS", {})["prepare_threshold"] = None

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = env("TIME_ZONE", default="UTC")
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static & media
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Optional Supabase Storage for uploaded images (required on Vercel, whose
# disk is read-only). Leave SUPABASE_URL empty to store files in MEDIA_ROOT.
SUPABASE_URL = env("SUPABASE_URL", default="")
SUPABASE_SERVICE_KEY = env("SUPABASE_SERVICE_KEY", default="")
SUPABASE_BUCKET = env("SUPABASE_BUCKET", default="media")

if DEBUG or ON_VERCEL:
    # Vercel has no collectstatic step: WhiteNoise serves files straight
    # from the app/static folders instead.
    _static_backend = "django.contrib.staticfiles.storage.StaticFilesStorage"
    WHITENOISE_USE_FINDERS = True
else:
    _static_backend = "whitenoise.storage.CompressedManifestStaticFilesStorage"

STORAGES = {
    "default": {
        "BACKEND": "listings.storage.SupabaseStorage"
        if SUPABASE_URL
        else "django.core.files.storage.FileSystemStorage"
    },
    "staticfiles": {"BACKEND": _static_backend},
}

MEDIA_URL = "/media/"
# Demo hosting only: let Django serve uploaded/generated images when
# DEBUG is False (no separate file server). Use a CDN/object storage for
# real production traffic.
SERVE_MEDIA = env("SERVE_MEDIA")
MEDIA_ROOT = BASE_DIR / "media"

# Uploaded images: keep them reasonably small.
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# ---------------------------------------------------------------------------
# Email (all values from env; console backend prints mail in development)
# ---------------------------------------------------------------------------
EMAIL_BACKEND = env(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env("EMAIL_PORT")
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env("EMAIL_USE_TLS")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="webmaster@localhost")
# Optional: where new inquiry notifications are sent. Empty = no email.
INQUIRY_NOTIFY_EMAIL = env("INQUIRY_NOTIFY_EMAIL", default="")

# ---------------------------------------------------------------------------
# Forms: basic rate limiting for inquiries (per IP)
# ---------------------------------------------------------------------------
INQUIRY_RATE_LIMIT = env("INQUIRY_RATE_LIMIT")  # max submissions...
INQUIRY_RATE_WINDOW = env("INQUIRY_RATE_WINDOW")  # ...per this many seconds
# Request header holding the real client IP when behind a trusted proxy.
# Vercel sets X-Real-IP itself, so it is trusted there by default.
CLIENT_IP_HEADER = env(
    "CLIENT_IP_HEADER", default="HTTP_X_REAL_IP" if ON_VERCEL else ""
)

CACHES = {
    "default": env.cache("CACHE_URL", default="locmemcache://premier-estates")
}

# ---------------------------------------------------------------------------
# Security hardening (active when DEBUG is False)
# ---------------------------------------------------------------------------
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env("SECURE_SSL_REDIRECT")
    SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=0)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="WARNING")},
}
