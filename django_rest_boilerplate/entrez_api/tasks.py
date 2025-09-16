import logging

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError
from django.core.cache import cache

from exceptions.entrez_exceptions import EntrezFetchError, EntrezXMLError, EntrezMissingFieldError, EntrezMissingFieldError
from services.entrez_service import fetch_nucleotide_sequence
from simonssolution import settings

logger = logging.getLogger(__name__)

@shared_task(
    bind=True,
    max_retries=settings.CELERY_MAX_RETRIES,
    default_retry_delay=settings.CELERY_FETCH_DELAY_SECONDS
)  # retries up to 5 times, 60 sec apart with default .env
def fetch_and_cache_sequence(self):
    # fetch nucleotide from external API
    try:
        logger.debug("fetching nucleotide sequence in shared task")
        sequence = fetch_nucleotide_sequence(settings.NUCLEOTIDE_ID)
    except (EntrezFetchError, EntrezXMLError, EntrezMissingFieldError) as e:
        logger.warning(f"Fetch failed: {e}. Retrying...")

        try:
            # Retry the task after default_retry_delay
            raise self.retry(exc=e)
        except MaxRetriesExceededError:
            logger.error(f"Max retries exceeded. Could not fetch nucleotide sequence: {e}")
            return

    # cache so we can get it quick and don't need to waste a network call
    try:
        cache.set("NUCLEOTIDE_SEQUENCE", sequence, timeout=settings.CACHE_TTL_SECONDS)
        logger.info("Fetched nucleotide sequence and cached it.")
    except Exception as e:
        logger.error(f"Failed to fetch nucleotide sequence: {e}")
    finally:
        # release lock
        cache.delete(settings.CACHE_LOCK_KEY)


