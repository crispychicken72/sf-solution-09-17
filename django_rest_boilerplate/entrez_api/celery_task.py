import json
import logging
import re
from celery import shared_task
from services.chunker import read_sequence_chunk, get_task_match_file

logger = logging.getLogger(__name__)

# had to put this here cause I was having circular import issues :(
# Process a slice of the sequence file and append regex matches to a JSONL file.
@shared_task(bind=True)
def process_chunk(self, nucleotide_id: int, start: int, end: int, regex_dict: dict, task_id: str):
    # only read from sequence file from start position to end
    logger.info("process_chunk started for nucleotide %s range %s-%s task_id=%s", nucleotide_id, start, end, task_id)
    sequence_chunk = read_sequence_chunk(nucleotide_id, start, end)
    matches = []

    for match in re.finditer(regex_dict["pattern"], sequence_chunk):
        matches.append({
            "start": start + match.start(),
            "end": start + match.end(),
            "match": match.group()
        })
        # NOTE: BUG this will do a check on each chunk but we need on just the first, I'll have to leave this as a stretch goal
        # if not regex_dict["global_match"]:
        #     break

    # create match file
    file_path = get_task_match_file(task_id)
    with file_path.open("a") as f:
        for m in matches:
            f.write(json.dumps(m) + "\n")

    logger.debug(f"Processed chunk from {start}-{end}, wrote {len(matches)} matches to file {file_path}")
