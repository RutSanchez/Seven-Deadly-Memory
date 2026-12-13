"""Configuración del FRONTEND (Django con plantillas, sin base de datos).

Es la única cara visible desde internet (a través del túnel). No toca PostgreSQL:
guarda los JWT en la SESIÓN DEL SERVIDOR (archivos en un volumen) y consume el backend
mediante API_BASE_URL (dirección interna de Nginx). El navegador nunca ve los tokens.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _lista(nombre, defecto=""):
    return [x.strip() for x in os.environ.get(nombre, defecto).split(",") if x.strip()]


DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "clave-solo-para-desarrollo-local"
    else:
        raise RuntimeError("Falta la variable de entorno DJANGO_SECRET_KEY.")

# El dominio público llega en el encabezado Host a través del túnel; 127.0.0.1 es el healthcheck.
ALLOWED_HOSTS = _lista("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = _lista("DJANGO_CSRF_TRUSTED_ORIGINS")

# ------------------------------------------------------------------ conexión con la API
# Dirección INTERNA que genera Nginx dentro de la red de Docker (nunca es pública).
API_BASE_URL = os.environ.get("API_BASE_URL", "http://nginx/api").rstrip("/")
API_SERVICE_USER = os.environ.get("API_SERVICE_USER", "")
API_SERVICE_PASSWORD = os.environ.get("API_SERVICE_PASSWORD", "")
API_TIMEOUT_CONEXION = float(os.environ.get("API_TIMEOUT_CONEXION", "3"))
API_TIMEOUT_LECTURA = float(os.environ.get("API_TIMEOUT_LECTURA", "10"))

# ------------------------------------------------------------------ HTTPS / cookies
# Cloudflare termina TLS y reenvía X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0" if DEBUG else "1") == "1"
SESSION_COOKIE_SECURE = COOKIE_SECURE
CSRF_COOKIE_SECURE = COOKIE_SECURE
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * int(os.environ.get("SESSION_HORAS", "24"))  # = vida del refresh token

# La redirección HTTP→HTTPS la hace Cloudflare ("Always Use HTTPS"). Si se prefiere que la
# haga Django, FRONTEND_SSL_REDIRECT=1 (requiere que el túnel envíe X-Forwarded-Proto).
SECURE_SSL_REDIRECT = os.environ.get("FRONTEND_SSL_REDIRECT", "0") == "1"
SECURE_REDIRECT_EXEMPT = [r"^salud/$"]
SECURE_HSTS_SECONDS = 0 if DEBUG else int(os.environ.get("HSTS_SEGUNDOS", str(60 * 60 * 24 * 30)))
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
# W008: la redirección la hace el borde (Cloudflare). W021: el "preload" de HSTS es irreversible,
# por eso no se activa por defecto.
SILENCED_SYSTEM_CHECKS = ["security.W021"] + ([] if SECURE_SSL_REDIRECT else ["security.W008"])

# ------------------------------------------------------------------ aplicación
INSTALLED_APPS = [
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "web",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "web.middleware.CabecerasSeguridad",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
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
                "django.template.context_processors.request",
                "django.contrib.messages.context_processors.messages",
                "web.contexto.sesion",
            ],
        },
    },
]

# Sin base de datos: las sesiones viven en archivos (volumen frontend_sessions).
DATABASES = {}
SESSION_ENGINE = "django.contrib.sessions.backends.file"
SESSION_FILE_PATH = os.environ.get("SESSIONS_DIR", str(BASE_DIR / ".sessions"))
Path(SESSION_FILE_PATH).mkdir(parents=True, exist_ok=True)
MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"

LANGUAGE_CODE = "es"
TIME_ZONE = os.environ.get("TIME_ZONE", "America/Tegucigalpa")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = Path(os.environ.get("STATIC_ROOT", str(BASE_DIR / "staticfiles")))
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
if DEBUG:  # sin manifest para desarrollo/pruebas
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}
