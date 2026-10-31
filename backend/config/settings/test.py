"""Test settings for fast, deterministic unit and integration tests."""

from .base import *  # noqa: F403

DEBUG = False
TESTING = True
SECRET_KEY = "test_secret_key_never_used_in_production"

# In-memory database for ultra-fast, isolated test runs
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Fast password hasher for tests
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Eager Celery execution
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# In-memory email backend for testing verification and password reset flows
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Relax throttling in tests to avoid test suite flakiness
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # noqa: F405
    "anon": "1000/minute",
    "user": "1000/minute",
    "login": "1000/minute",
    "upload": "1000/day",
}
