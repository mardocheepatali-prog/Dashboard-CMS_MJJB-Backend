"""Réglages du backend. Tout ce qui change d'un serveur à l'autre vient du fichier .env."""
import base64
import hashlib
import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def booleen(nom, defaut=False):
    return os.getenv(nom, str(defaut)).strip().lower() in ("1", "true", "oui", "yes")


def liste(nom, defaut=""):
    return [v.strip() for v in os.getenv(nom, defaut).split(",") if v.strip()]


DEBUG = booleen("DEBUG")
SECRET_KEY = os.getenv("SECRET_KEY") or ("cle-de-developpement-a-ne-jamais-utiliser-en-ligne" if DEBUG else "")
CLE_CHIFFREMENT = os.getenv("CLE_CHIFFREMENT") or (
    base64.urlsafe_b64encode(hashlib.sha256(b"developpement").digest()).decode() if DEBUG else ""
)
if not SECRET_KEY or not CLE_CHIFFREMENT:
    raise ImproperlyConfigured(
        "SECRET_KEY et CLE_CHIFFREMENT sont obligatoires quand DEBUG=False. "
        "Copiez .env.example en .env, puis lancez : python manage.py generer_cles"
    )

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
CONNEXION_ESSAI = DEBUG and booleen("CONNEXION_ESSAI")

ALLOWED_HOSTS = liste("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = liste("ORIGINES_AUTORISEES", "http://localhost:5173,http://127.0.0.1:5173")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "comptes",
    "causeries",
    "patients",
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
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {
    "default": dj_database_url.parse(
        os.getenv("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60
    )
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "comptes.Membre"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Lome"
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Les photos ne sont jamais servies directement : elles passent par l'API, après contrôle de l'accès.
MEDIA_ROOT = BASE_DIR / "media"
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
TAILLE_MAX_PHOTO = 10 * 1024 * 1024
PHOTOS_MAX_PAR_EVENEMENT = 4

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["comptes.authentification.SessionStricte"],
    "DEFAULT_PERMISSION_CLASSES": ["comptes.permissions.EstAccepte"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"]
    + (["rest_framework.renderers.BrowsableAPIRenderer"] if DEBUG else []),
    "DEFAULT_THROTTLE_RATES": {"connexion": "20/min"},
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SESSION_COOKIE_AGE = 60 * 60 * 12
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# La fenêtre de connexion Google doit pouvoir répondre à la page.
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin-allow-popups"
if not DEBUG:
    SECURE_SSL_REDIRECT = booleen("REDIRECTION_HTTPS", True)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
