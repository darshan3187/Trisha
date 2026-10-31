"""Celery application configuration for background IPO analysis tasks."""

import os

from celery import Celery
from kombu import Queue

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("ipo_analyzer")

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Separate queues per docs/Scalability.md section 5.3
app.conf.task_queues = (
    Queue("parse", routing_key="task.parse"),
    Queue("llm", routing_key="task.llm"),
    Queue("light", routing_key="task.light"),
)

app.conf.task_default_queue = "light"
app.conf.task_default_routing_key = "task.light"

# Load task modules from all registered Django apps.
app.autodiscover_tasks()
