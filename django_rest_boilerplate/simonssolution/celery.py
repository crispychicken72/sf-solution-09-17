import os
from celery import Celery

from simonssolution import settings

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simonssolution.settings")

app = Celery("simonssolution")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = settings.CELERY_BEAT_SCHEDULE