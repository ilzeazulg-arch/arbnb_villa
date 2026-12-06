"""
Configuración del proyecto Villa de Allende — Turismo & Alojamientos.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-villa-allende-cambia-esta-clave-en-produccion",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() in ("1", "true", "yes")
ALLOWED_HOSTS = ["*"]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "core",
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

ROOT_URLCONF = "villaallende.urls"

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
                "core.context.nav_links",
                "core.views.panel.mensajes_pendientes",
            ],
        },
    },
]

WSGI_APPLICATION = "villaallende.wsgi.application"

# ---- Base de datos: Postgres en producción (DATABASE_URL), SQLite en local ----
if os.environ.get("DATABASE_URL"):
    import dj_database_url
    DATABASES = {"default": dj_database_url.parse(os.environ["DATABASE_URL"], conn_max_age=60, ssl_require=True)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "/cuenta/login/"  # ruta directa (redirect_to_login no resuelve nombres)
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"

# ---- Correo (SMTP). Sin variables => consola (útil en desarrollo) ----
SMTP_HOST = os.environ.get("SMTP_HOST", "")
if SMTP_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = SMTP_HOST
    EMAIL_PORT = int(os.environ.get("SMTP_PORT", "587"))
    EMAIL_USE_TLS = os.environ.get("SMTP_TLS", "true").lower() != "false"
    EMAIL_HOST_USER = os.environ.get("SMTP_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("SMTP_PASS", "")
    # Límite de tiempo para conectar/enviar: sin esto, un SMTP colgado
    # bloquea al worker de gunicorn hasta que Render lo mata (500).
    EMAIL_TIMEOUT = int(os.environ.get("EMAIL_TIMEOUT", "12"))
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "Villa de Allende <no-reply@villadeallende.mx>")
# Brevo (API HTTPS): la red de Render bloquea el SMTP saliente, así que los
# correos salen por la API de Brevo. Crear cuenta gratis en brevo.com (300/día).
BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "")
# Correo del administrador que recibe los mensajes de contacto
CONTACTO_EMAIL = os.environ.get("CONTACTO_EMAIL", "")

# ---- WhatsApp. Prioridad: Green API (QR) → CallMeBot → Twilio → pendiente ----
GREENAPI_ID_INSTANCE = os.environ.get("GREENAPI_ID_INSTANCE", "")
GREENAPI_API_TOKEN = os.environ.get("GREENAPI_API_TOKEN", "")
CALLMEBOT_APIKEY = os.environ.get("CALLMEBOT_APIKEY", "")
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")  # sandbox
WHATSAPP_DESTINO = os.environ.get("WHATSAPP_DESTINO", "whatsapp:+5215615535795")
