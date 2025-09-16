import logging
from pathlib import Path
import requests
from celery import group
from models.regex_models import Regex
from services.chunker import get_sequence_path
from entrez_api.celery_task import process_chunk
from simonssolution import settings
from entrez_api.tasks import fetch_and_store_sequence, fetch_sequence_range

logger = logging.getLogger(__name__)
#
# def fetch_and_process_stream(nucleotide_id: int, regex: Regex = None, task_id: str = None):
#     """
#     Dispatch regex tasks for a nucleotide sequence from cache.
#     If cache doesn't exist, trigger Celery task to fetch sequence and inform user to try again later.
#     """
#     cache_file = get_sequence_path(nucleotide_id)
#     group_result = None
#
#     if not cache_file.exists():
#         print("HERE")
#         # Trigger Celery to refresh cache
#         fetch_and_store_sequence.delay(nucleotide_id)
#         logger.info(f"Cache missing for nucleotide {nucleotide_id}. Celery task triggered.")
#         return None  # Indicates to user: try again later
#
#     # Read cached sequence in chunks and dispatch regex tasks
#     chunk_size = settings.FILE_READ_CHUNK_SIZE
#     tasks = []
#     bytes_written = 0
#
#     with cache_file.open("r") as f:
#         # keep reading till we run out of chunks
#         while True:
#             chunk = f.read(chunk_size)
#             if not chunk:
#                 break  # EOF
#
#             start_offset = bytes_written # how many indexes we've written
#             end_offset = start_offset + len(chunk)
#             bytes_written = end_offset # update where we are at index wise in the file
#
#             # apply the regex to the chunk we have from the start to the end range of the sequence
#             if regex and task_id:
#                 tasks.append(
#                     process_chunk.s(
#                         nucleotide_id,
#                         start_offset,
#                         end_offset,
#                         {"pattern": regex.pattern, "global_match": regex.global_match},
#                         task_id
#                     )
#                 )
#
#     if tasks:
#         group_result = group(tasks).apply_async()
#         logger.info(f"Dispatched {len(tasks)} regex tasks for nucleotide {nucleotide_id} (task_id={task_id})")
#
#     return group_result


def parallel_fetch(nucleotide_id: int, total_length: int, fetch_chunk_size: int = 5_000_000):
    """
    Split sequence into ranges and dispatch multiple fetch tasks.
    """
    tasks = []
    start = 0
    while start < total_length:
        end = min(start + fetch_chunk_size, total_length)
        tasks.append(fetch_sequence_range.s(nucleotide_id, start, end))
        start = end

    group_result = group(tasks).apply_async()
    return group_result