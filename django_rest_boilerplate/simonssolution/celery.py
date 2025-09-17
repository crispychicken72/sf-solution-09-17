import os
from celery import Celery

from simonssolution import settings

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simonssolution.settings")

app = Celery("simonssolution")
app.config_from_object("django.conf:settings", namespace="CELERY")
# Ensure Celery uses Django logging configuration
try:
    # dictConfig will be applied by Django when settings are imported, but ensure logging module
    # is configured for workers as well.
    import logging.config
    logging.config.dictConfig(settings.LOGGING)
except Exception:
    # If logging config is not present or fails, fall back to basicConfig to ensure console output
    import logging
    logging.basicConfig(level=logging.DEBUG)
app.conf.update(
    worker_concurrency=4,
    worker_max_tasks_per_child=100
)
app.autodiscover_tasks()

app.conf.beat_schedule = settings.CELERY_BEAT_SCHEDULE