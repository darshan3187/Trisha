"""Production settings enforcing strict security standards."""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

DEBUG = False

# Production MUST supply a valid, strong SECRET_KEY
prod_secret = env("SECRET_KEY", default="")  # noqa: F405
if not prod_secret or "insecure" in prod_secret or "dev" in prod_secret:
    raise ImproperlyConfigured("Production environment requires a strong, non-default SECRET_KEY.")
SECRET_KEY = prod_secret

allowed_hosts = env("ALLOWED_HOSTS")  # noqa: F405
if not allowed_hosts or "*" in allowed_hosts:
    raise ImproperlyConfigured(
        "Production ALLOWED_HOSTS must be explicitly defined and cannot contain wildcards."
    )
ALLOWED_HOSTS = allowed_hosts

# Security Headers & SSL
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)  # noqa: F405 # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Cookies HttpOnly & SameSite
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# Ensure celery uses real broker in prod
CELERY_TASK_ALWAYS_EAGER = False
