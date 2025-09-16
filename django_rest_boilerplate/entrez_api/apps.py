# entrez_api/apps.py
import os

from django.apps import AppConfig
from django.core.cache import cache

from simonssolution import settings
from .tasks import fetch_and_cache_sequence

class EntrezApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "entrez_api"

    def ready(self):
        """
        Nucleotide sequence fetch on startup.
        Celery task handles retries, caching, and periodic fetching.
        """
        # I was having issues where this was running multiple times hence the below checks
        # Skip if this is the Celery worker container
        if os.environ.get("CELERY_WORKER") == "True":
            return

        # only one task will be queued across all containers
        # we will have a celery container and a django_app container
        # we should fetch on initialization of the django_app container
        if cache.add(settings.CACHE_LOCK_KEY, "locked", settings.CACHE_LOCK_TIMEOUT):
            fetch_and_cache_sequence.delay()