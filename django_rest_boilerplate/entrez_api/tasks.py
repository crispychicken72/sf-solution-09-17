import logging
from celery import shared_task
from celery.exceptions import MaxRetriesExceededError
import requests
from services.chunker import get_sequence_path
from simonssolution import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def write_sequence_chunk(self, nucleotide_id: int, offset: int, sequence_chunk: str):
    """
    Append sequence_chunk to the cache file at the given offset.
    """
    path = get_sequence_path(nucleotide_id)

    # open in append mode (or you could do a thread-safe approach)
    with path.open("a") as f:
        f.write(sequence_chunk)


@shared_task(
    bind=True,
    max_retries=settings.CELERY_MAX_RETRIES,
    default_retry_delay=settings.CELERY_FETCH_DELAY_SECONDS
)
def fetch_and_store_sequence(self, nucleotide_id: int):
    chunk_size = 1024 * 1024  # 1 MB per write

    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    params = {"db":"nucleotide","id":nucleotide_id,"rettype":"fasta","retmode":"xml"}

    response = requests.get(url, params=params, stream=True)
    response.raise_for_status()

    buffer = ""
    offset = 0
    in_sequence = False

    logger.info("Starting fetch_and_store_sequence for nucleotide %s", nucleotide_id)
    for chunk in response.iter_content(chunk_size=chunk_size, decode_unicode=True):
        buffer += chunk

        # detect start of sequence
        if not in_sequence:
            start_idx = buffer.find("<TSeq_sequence>")
            if start_idx != -1:
                buffer = buffer[start_idx + len("<TSeq_sequence>"):]
                in_sequence = True
            else:
                # keep only last few chars in case tag is split
                if len(buffer) > len("<TSeq_sequence>"):
                    buffer = buffer[-len("<TSeq_sequence>"):]
                continue

        # process sequence in buffer
        while True:
            end_idx = buffer.find("</TSeq_sequence>")
            if end_idx == -1:
                # no end tag yet; write everything except maybe the last few chars in case they split a tag
                if len(buffer) > 1024:  # leave last 1KB in buffer
                    seq_chunk = buffer[:-1024].replace("\n","").strip()
                    write_sequence_chunk.delay(nucleotide_id, offset, seq_chunk)
                    offset += len(seq_chunk)
                    buffer = buffer[-1024:]
                break
            else:
                # found end tag; write up to it
                seq_chunk = buffer[:end_idx].replace("\n","").strip()
                write_sequence_chunk.delay(nucleotide_id, offset, seq_chunk)
                offset += len(seq_chunk)
                buffer = ""  # clear buffer
                in_sequence = False
                break
