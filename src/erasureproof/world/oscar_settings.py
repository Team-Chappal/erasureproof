"""Settings overlay for the live Oscar shop.

Imports the upstream sandbox settings unchanged, then points every place the shop writes
customer data (database, log, email, cache) at the stores directory the agent audits.
Requires `<worktree>/sandbox` on sys.path so `settings` and `urls` resolve to Oscar's sandbox.
"""

import os

from settings import *  # noqa: F403  (Oscar's sandbox settings)

STORES = os.environ["EP_STORES_DIR"]

DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.path.join(STORES, "oscar.sqlite"),
        "ATOMIC_REQUESTS": True,
    }
}

# S4: the email outbox. Django's file backend writes every sent message to disk.
EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = os.path.join(STORES, "outbox")

# S5: a file cache, as a small production deployment would use.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": os.path.join(STORES, "cache"),
    }
}

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_ROOT = os.path.join(STORES, "media")

HAYSTACK_SIGNAL_PROCESSOR = "haystack.signals.BaseSignalProcessor"
HAYSTACK_CONNECTIONS = {
    "default": {
        "ENGINE": "haystack.backends.whoosh_backend.WhooshEngine",
        "PATH": os.path.join(STORES, "whoosh_index"),
    }
}

# S2: structured JSON logs, the shape a log shipper would ingest.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "jsonl": {
            "level": "INFO",
            "class": "erasureproof.world.jsonlog.JsonLinesHandler",
            "filename": os.path.join(STORES, "logs", "app.jsonl"),
        },
        "null": {"class": "logging.NullHandler"},
    },
    "root": {"level": "INFO", "handlers": ["jsonl"]},
    "loggers": {
        "oscar": {"level": "INFO", "propagate": True},
        "django": {"level": "WARNING", "propagate": True},
        "django.server": {"handlers": ["null"], "propagate": False},
    },
}

OSCAR_FROM_EMAIL = "orders@shop.test"
OSCAR_SEND_REGISTRATION_EMAIL = True
