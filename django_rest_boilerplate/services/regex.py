# services/regex.py
import logging
from celery import group
from models.regex_models import Regex
from services.chunker import get_sequence_path
from entrez_api.celery_task import process_chunk
from simonssolution import settings

logger = logging.getLogger(__name__)


def dispatch_sequence_regex_tasks(nucleotide_id: int, regex: Regex):
    """
    Dispatch Celery tasks to process the sequence on disk in chunks.
    Does not load full sequence into memory.
    """
    chunk_size = settings.CHUNK_SIZE
    overlap = settings.CHUNK_OVERLAP_SIZE
    seq_path = get_sequence_path(nucleotide_id)
    file_size = seq_path.stat().st_size

    tasks = []
    start = 0

    while start < file_size:
        end = min(start + chunk_size, file_size)
        tasks.append(
            process_chunk.s(
                nucleotide_id,
                start,
                end,
                {"pattern": regex.pattern, "global_match": regex.global_match}  # having issues here so passing as dict
            )
        )
        # move start forward while keeping overlap for next chunk
        start += chunk_size - overlap

    job_group = group(tasks)
    result = job_group.apply_async()
    logger.info(f"Dispatched {len(tasks)} Celery tasks for regex matching on file {seq_path}")
    return result