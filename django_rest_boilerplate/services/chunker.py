from pathlib import Path
from django.conf import settings

CACHE_DIR = Path(settings.BASE_DIR) / ".entrez_cache"
CACHE_DIR.mkdir(exist_ok=True)

# where we are caching in local filesystem
def get_sequence_path(nucleotide_id: int) -> Path:
    return CACHE_DIR / f"sequence_{nucleotide_id}.txt"

# we don't want to read the entire file since it could be massive
def read_sequence_chunk(nucleotide_id: int, start: int, end: int) -> str:
    path = get_sequence_path(nucleotide_id)
    with path.open("r") as f:  # FASTA is ASCII, safe to use text mode
        f.seek(start)
        return f.read(end - start)


# Create a match file for this task
def get_task_match_file(task_id: str) -> Path:
    matches_dir = Path(settings.BASE_DIR) / ".matches"
    matches_dir.mkdir(exist_ok=True)
    return matches_dir / f"{task_id}.jsonl" # This took me a bit of time, we want each line to be it's own object
