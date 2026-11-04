"""Development settings with local execution fallbacks."""

import socket
from urllib.parse import urlparse

from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
CORS_ALLOW_ALL_ORIGINS = True

# In local dev environment without Redis running, allow eager Celery tasks
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)  # noqa: F405

# Console email backend for local verification flow
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# If PostgreSQL is configured in DATABASE_URL but no local daemon is listening,
# automatically fallback to SQLite for local development convenience.
db_url = env.str("DATABASE_URL", default="")  # noqa: F405
if "postgres" in db_url:
    try:
        parsed = urlparse(db_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 5432
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex((host, port)) != 0:
                # Port closed: fallback to SQLite
                sqlite_path = PROJECT_ROOT / "data" / "db.sqlite3"  # noqa: F405
                sqlite_path.parent.mkdir(parents=True, exist_ok=True)
                DATABASES = {  # noqa: F405
                    "default": {
                        "ENGINE": "django.db.backends.sqlite3",
                        "NAME": sqlite_path,
                    }
                }
    except Exception:
        pass
