import logging
from celery import shared_task
from celery.exceptions import MaxRetriesExceededError
import requests
from services.chunker import get_sequence_path
from simonssolution import settings

logger = logging.getLogger(__name__)

@shared_task(
    bind=True,
    max_retries=settings.CELERY_MAX_RETRIES,
    default_retry_delay=settings.CELERY_FETCH_DELAY_SECONDS
)
def fetch_and_store_sequence(self, nucleotide_id: int):
    cache_file = get_sequence_path(nucleotide_id)
    chunk_size = 1024 * 1024  # 1 MB per write

    try:
        logger.info(f"Fetching nucleotide {nucleotide_id} from NCBI (XML)")
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        params = {
            "db": "nucleotide",
            "id": nucleotide_id,
            "rettype": "fasta",
            "retmode": "xml",
        }

        response = requests.get(url, params=params, stream=True)
        response.raise_for_status()

        # Stream XML parsing
        buffer = ""
        with cache_file.open("w") as f:
            # iterparse requires a file-like object, so we feed chunks
            for chunk in response.iter_content(chunk_size=chunk_size, decode_unicode=True):
                buffer += chunk

                # Attempt to parse complete <TSeq_sequence> elements
                while "<TSeq_sequence>" in buffer and "</TSeq_sequence>" in buffer:
                    start = buffer.index("<TSeq_sequence>") + len("<TSeq_sequence>")
                    end = buffer.index("</TSeq_sequence>")
                    sequence = buffer[start:end].replace("\n", "").strip()
                    f.write(sequence)
                    buffer = buffer[end + len("</TSeq_sequence>"):]

        logger.info(f"FASTA sequence extracted from XML and stored at {cache_file}")
        return str(cache_file)

    except Exception as exc:
        logger.warning(f"Fetch failed: {exc}. Retrying...")
        try:
            raise self.retry(exc=exc)
        except MaxRetriesExceededError:
            logger.error(f"Max retries exceeded for nucleotide {nucleotide_id}: {exc}")

@shared_task(bind=True, max_retries=settings.CELERY_MAX_RETRIES, default_retry_delay=settings.CELERY_FETCH_DELAY_SECONDS)
def fetch_sequence_range(self, nucleotide_id: int, start: int, end: int):
    """
    Fetch a subrange of the nucleotide sequence from NCBI in XML and append to cache.
    """
    cache_file = get_sequence_path(nucleotide_id)
    chunk_size = 1024 * 1024  # 1 MB per HTTP chunk

    try:
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        params = {
            "db": "nucleotide",
            "id": nucleotide_id,
            "rettype": "fasta",
            "retmode": "xml",
            "seq_start": start,
            "seq_stop": end,
        }

        response = requests.get(url, params=params, stream=True)
        response.raise_for_status()

        buffer = ""
        # append to cache file
        with cache_file.open("a") as f:
            for chunk in response.iter_content(chunk_size=chunk_size, decode_unicode=True):
                buffer += chunk
                # extract <TSeq_sequence> elements as they complete
                while "<TSeq_sequence>" in buffer and "</TSeq_sequence>" in buffer:
                    s = buffer.index("<TSeq_sequence>") + len("<TSeq_sequence>")
                    e = buffer.index("</TSeq_sequence>")
                    sequence = buffer[s:e].replace("\n", "").strip()
                    f.write(sequence)
                    buffer = buffer[e + len("</TSeq_sequence>"):]

        logger.info(f"Fetched range {start}-{end} for nucleotide {nucleotide_id}")
        return True

    except Exception as exc:
        logger.warning(f"Fetch failed: {exc}. Retrying...")
        try:
            raise self.retry(exc=exc)
        except MaxRetriesExceededError:
            logger.error(f"Max retries exceeded for nucleotide {nucleotide_id} range {start}-{end}: {exc}")