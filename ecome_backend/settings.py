from pathlib import Path
from datetime import timedelta  # sets token expiry times
from dotenv import load_dotenv  # loads your .env file
import os  # reads env variables

load_dotenv()  # activate .env loading — call only once
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-3!kb!@8d6k!z0c3vbm%c9jle)l*xh0d5&mnhfp73o4+l@!70p3",
)

# SECURITY WARNING: don't run with debug turned on in production!
# Defaults to False so a missing env var can never expose debug pages in prod.
DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() in ("1", "true", "yes")

def _clean_host(value: str) -> str:
    """Accept 'https://example.com/' style values and return a bare hostname."""
    host = value.strip().strip("/")
    for scheme in ("https://", "http://"):
        if host.startswith(scheme):
            host = host[len(scheme) :]
    return host.split("/")[0]


ALLOWED_HOSTS = [
    _clean_host(host)
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if _clean_host(host)
]

# Render injects this automatically — allow the service's public hostname.
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Frontend origin used for CORS and password-reset links.
FRONTEND_DOMAIN = (os.getenv("FRONTEND_DOMAIN") or "").strip().rstrip("/") or None

# Render terminates TLS at its proxy and forwards the original scheme.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


# Application definition

INSTALLED_APPS = [
    # ** Django's built-in apps
    "cloudinary",
    # NOTE: django-cloudinary-storage is installed for its storage backend only.
    # Its AppConfig shadows Django's collectstatic command and still reads the
    # removed STATICFILES_STORAGE setting, which crashes on Django 6. So the
    # package is intentionally NOT listed here; STORAGES below still uses it.
    "django.contrib.admin",
    # Admin interface for managing users, products, orders, etc.
    "django.contrib.auth",
    # Provides authentication framework, user management, and permissions system.
    "django.contrib.contenttypes",
    # "django.contrib.sites",  # Optional, needed if you use Django's sites framework for multi-site support.
    "django.contrib.sessions",
    # "django.contrib.messages",  # Optional, provides messaging framework for user notifications.
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Manages static files (CSS, JavaScript, images) for your project.
    # *** Third party packages
    "rest_framework",
    "corsheaders",
    # ***Your apps
    # "users",
    "store",
    # "products",
    # "cart",
    # "orders",
]


REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

# --- Email configuration ---------------------------------------------
# Gmail SMTP requires a valid EMAIL_HOST_USER / EMAIL_HOST_PASSWORD in a
# .env file.  When they are missing (local development / no .env), fall
# back to the console backend: Django prints the verification email to
# the runserver terminal instead of failing to connect to smtp.gmail.com.
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")

if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = "smtp.gmail.com"
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = "no-reply@localhost"


AUTH_USER_MODEL = "store.User"
# settings.py



# --- CORS / CSRF ---------------------------------------------------------
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",  # React dev server
    "http://127.0.0.1:5173",
]
CORS_ALLOWED_ORIGINS = list(CSRF_TRUSTED_ORIGINS)
if FRONTEND_DOMAIN:
    CORS_ALLOWED_ORIGINS.append(FRONTEND_DOMAIN)
    CSRF_TRUSTED_ORIGINS.append(FRONTEND_DOMAIN)
if RENDER_EXTERNAL_HOSTNAME:
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # serves collected static files
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# Debug toolbar is a development-only tool; keep it out of production.
if DEBUG:
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE.insert(1, "debug_toolbar.middleware.DebugToolbarMiddleware")

ROOT_URLCONF = "ecome_backend.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "ecome_backend.wsgi.application"


# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases
# ✅ New — points to NeonDB
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME"),
        "USER": os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST": os.getenv("DB_HOST"),
        "PORT": os.getenv("DB_PORT", "5432"),
        "OPTIONS": {
            "sslmode": "require",
        },
    }
}
# settings.py

# Explicitly forcing os.environ.get guarantees Django grabs the fresh .env data on initialization
CLOUDINARY_STORAGE = {
    "CLOUD_NAME": os.getenv("CLOUD_NAME"),
    "API_KEY": os.getenv("API_KEY"),
    "API_SECRET": os.getenv("API_SECRET"),
}
import cloudinary

cloudinary.config(
    cloud_name=os.getenv("CLOUD_NAME"),
    api_key=os.getenv("API_KEY"),
    api_secret=os.getenv("API_SECRET"),
)

FLW_SECRET_KEY = os.getenv("FLW_SECRET_KEY")
# FRONTEND_DOMAIN is read near the top of this file (used by CORS/CSRF).

# Modern Django 6.x Storage Route Mapping
STORAGES = {
    "default": {
        # This securely intercepts user and product images and pushes them to Cloudinary
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
    },
    "staticfiles": {
        # WhiteNoise serves the collected static files (admin CSS, DRF assets).
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# # 2. The legacy fallback string — matching StaticCloudinaryStorage
# STATICFILES_STORAGE = "cloudinary_storage.storage.StaticCloudinaryStorage"

# Password validation...
# Password validation
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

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


# Internationalization
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.0/howto/static-files/

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # ◄ Make sure this line is present!
MEDIA_URL = (
    "/media/"  # ◄ REQUIRED: Telling Django how to route media fallbacks dynamically
)


INTERNAL_IPS = [
    "127.0.0.1",
]