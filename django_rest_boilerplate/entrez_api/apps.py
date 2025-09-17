import os
from django.apps import AppConfig
from django.core.cache import cache
from simonssolution import settings
from services.chunker import get_sequence_path

class EntrezApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "entrez_api"

    # def ready(self):
    #     # Skip if this is a Celery worker or beat container
    #     if os.environ.get("CELERY_WORKER", "False") == "False":
    #         return
    #
    #     # Clear cached nucleotide sequence on startup
    #     cache_file = get_sequence_path(settings.NUCLEOTIDE_ID)
    #     if cache_file.exists():
    #         cache_file.unlink()
    #
    #     # Use cache lock to ensure only one startup task is queued
    #     if cache.add(settings.CACHE_LOCK_KEY, "locked", settings.CACHE_LOCK_TIMEOUT):
    #         # Hacky but I'm running out of time - Avoid circular imports by importing here
    #         from entrez_api.tasks import fetch_and_store_sequence
    #         fetch_and_store_sequence.delay(settings.NUCLEOTIDE_ID)
