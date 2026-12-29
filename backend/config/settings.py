import os
import secrets
from datetime import timedelta
from pathlib import Path
from corsheaders.defaults import default_headers
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR.parent / ".env"
# Kompyuterda birinchi ishga tushirish: .env yo'q bo'lsa, tasodifiy kalit bilan lokal rejim yaratiladi.
if not ENV_FILE.exists() and "DJANGO_SECRET_KEY" not in os.environ:
    ENV_FILE.write_text(
        f"DJANGO_SECRET_KEY={secrets.token_urlsafe(48)}\nDJANGO_DEBUG=1\nLOCAL_MODE=1\n"
        f"DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1\n"
        f"CORS_ORIGINS=http://localhost:5173,http://localhost:5174\nTELEGRAM_BOT_SECRET={secrets.token_urlsafe(48)}\n",
        encoding="utf-8")
    print(f"Yaratildi: {ENV_FILE}")
load_dotenv(ENV_FILE, encoding="utf-8-sig")  # Notepad qo'shadigan BOM ham o'qiladi
env = os.environ.get
if not env("DJANGO_SECRET_KEY"):
    raise SystemExit(f"DJANGO_SECRET_KEY bo'sh. {ENV_FILE} faylini tekshiring yoki o'chirib, buyruqni qayta yuriting.")
# Lokal rejim: PostgreSQL va Redis o'rniga SQLite va xotira. Faqat DEBUG da.
LOCAL_MODE = env("LOCAL_MODE") == "1" and env("DJANGO_DEBUG") == "1"

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = env("DJANGO_DEBUG") == "1"
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
INSTALLED_APPS = ["daphne", "rest_framework_simplejwt.token_blacklist", "django.contrib.auth", "django.contrib.contenttypes", "rest_framework", "corsheaders", "apps.core", "apps.companies", "apps.accounts", "apps.drivers", "apps.vehicles", "apps.orders", "apps.deliveries", "apps.routes", "apps.tracking", "apps.finance", "apps.notifications", "apps.audit", "apps.analytics", "apps.telegram", "apps.places"]
AUTH_USER_MODEL = "accounts.User"
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "corsheaders.middleware.CorsMiddleware", "django.middleware.common.CommonMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware", "apps.audit.middleware.ErrorLogMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": env("POSTGRES_DB"), "USER": env("POSTGRES_USER"), "PASSWORD": env("POSTGRES_PASSWORD"),
    "HOST": env("POSTGRES_HOST"), "PORT": env("POSTGRES_PORT"),
    "OPTIONS": {"connect_timeout": 3},
}}
REDIS_URL = env("REDIS_URL", "redis://127.0.0.1:6379/0")
CORS_ALLOWED_ORIGINS = env("CORS_ORIGINS", "").split(",")
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.Pagination",
    "DEFAULT_FILTER_BACKENDS": ["rest_framework.filters.SearchFilter", "rest_framework.filters.OrderingFilter"],
    "EXCEPTION_HANDLER": "apps.core.errors.handler",
    "DEFAULT_THROTTLE_RATES": {"auth_ip": "30/min", "auth_email": "5/min"},
}
USE_TZ = True
TIME_ZONE = "Asia/Tashkent"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
CHANNEL_LAYERS = {"default": {"BACKEND": "channels_redis.core.RedisChannelLayer", "CONFIG": {"hosts": [REDIS_URL]}}}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL}}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=10),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "CHECK_REVOKE_TOKEN": True,
    "REVOKE_TOKEN_CLAIM": "hash_password",
}
AUTH_PASSWORD_VALIDATORS = [{"NAME": f"django.contrib.auth.password_validation.{n}"} for n in (
    "UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = (*default_headers, "x-logix")
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "localhost")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = True
PASSWORD_RESET_TIMEOUT = 3600
PANEL_URLS = {"admin": env("ADMIN_URL", "http://localhost:5173"), "director": env("DIRECTOR_URL", "http://localhost:5174")}
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 3600
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]
    REST_FRAMEWORK["NUM_PROXIES"] = 1
EMAIL_NOTIFICATIONS = env("EMAIL_NOTIFICATIONS") == "1"
TELEGRAM_BOT_SECRET = env("TELEGRAM_BOT_SECRET", "")
if LOCAL_MODE:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "local.sqlite3"}}
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
if DEBUG:  # haydovchi web paneli (eski .env larda 5175 yo'q)
    CORS_ALLOWED_ORIGINS = [*CORS_ALLOWED_ORIGINS, "http://localhost:5175"]
if env("EMAIL_HOST_USER") and env("EMAIL_HOST_PASSWORD"):  # SMTP to'ldirilsa, xat haqiqatan yuboriladi
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = env("EMAIL_HOST", "smtp.gmail.com")
    DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
EMAIL_TIMEOUT = 15
